"""A minimal SIP phone that answers calls, for a softphone on the same Wi-Fi (Linphone, Zoiper ...).

Just enough of SIP for one call at a time: REGISTER (always accepted, so a softphone can "log in"), INVITE, ACK, BYE,
CANCEL, OPTIONS, and our own BYE. Audio is G.711 mu-law over plain RTP, 8 kHz, 20 ms packets. No encryption: turn
media encryption off in the softphone. No login check, so the phone must only be reachable from a trusted network.

Audio in: 16-bit samples, 8 kHz, in `Call.rx`, one 20 ms frame (320 bytes) at a time, gaps filled with silence.
Audio out: `Call.play(pcm)` with 16-bit, 8 kHz samples; `await Call.drained()` waits for the end of what was queued.
"""
import asyncio
import audioop
import os
import re
import secrets

FRAME = 160                                   # samples in 20 ms at 8 kHz
SILENCE = b"\xff"                             # mu-law silence
MAX_GAP = 8000                                # a hole in the audio longer than 1 s is not filled


class Offer:
    """What a phone wants in an INVITE: where to send its audio, and whether we can speak its language."""

    def __init__(self, sdp):
        text = sdp.replace("\r\n", "\n")
        media = re.search(r"^m=audio (\d+) (\S+) ([\d ]+)$", text, re.M)
        host = re.search(r"^c=IN IP4 (\S+)", text, re.M)
        self.port = int(media.group(1)) if media else 0
        self.protocol = media.group(2) if media else ""
        self.formats = media.group(3).split() if media else []
        self.host = host.group(1) if host else ""

    def problem(self):
        """Why we cannot take this call, or None."""
        if not self.port or not self.host:
            return "no audio offered"
        if self.protocol != "RTP/AVP":
            return f"the phone offers {self.protocol}: turn media encryption off in the app"
        if "0" not in self.formats:
            return "the phone offers no mu-law audio"
        return None


def answer_sdp(ip, port):
    return ("v=0\r\n" f"o=ava 1 1 IN IP4 {ip}\r\n" "s=Ava\r\n" f"c=IN IP4 {ip}\r\n" "t=0 0\r\n"
            f"m=audio {port} RTP/AVP 0\r\n" "a=rtpmap:0 PCMU/8000\r\n" "a=ptime:20\r\n" "a=sendrecv\r\n")


def parse(data):
    """A SIP message -> (start line, {lowercase header: [values]}, body), or None."""
    head, _, body = data.decode("utf-8", "replace").partition("\r\n\r\n")
    lines = head.split("\r\n")
    headers = {}
    for line in lines[1:]:
        name, sep, value = line.partition(":")
        if sep:
            headers.setdefault(name.strip().lower(), []).append(value.strip())
    return (lines[0], headers, body) if lines[0] else None


def uri_host_port(contact, fallback):
    """('192.168.29.6', 58960) from `<sip:borrower@192.168.29.6:58960;transport=udp>`."""
    found = re.search(r"sip:(?:[^@>;]*@)?([^:;>]+)(?::(\d+))?", contact or "")
    return (found.group(1), int(found.group(2) or 5060)) if found else fallback


class Rtp(asyncio.DatagramProtocol):
    """The audio of one call: receives into `call.rx`, sends what `call.play` queued, every 20 ms."""

    def __init__(self, call):
        self.call, self.transport = call, None
        self.expected = None

    def connection_made(self, transport):
        self.transport = transport

    def datagram_received(self, data, addr):
        if len(data) < 12 or data[0] >> 6 != 2 or data[1] & 0x7F != 0:      # RTP v2, payload type 0 only
            return
        header = 12 + 4 * (data[0] & 0x0F)
        if data[0] & 0x10 and len(data) >= header + 4:
            header += 4 + 4 * int.from_bytes(data[header + 2:header + 4], "big")
        stamp = int.from_bytes(data[4:8], "big")
        samples = len(data) - header
        pcm = audioop.ulaw2lin(data[header:], 2)
        if self.expected is not None:
            gap = (stamp - self.expected) & 0xFFFFFFFF
            if gap >= 1 << 31:                                              # late or repeated: drop it
                return
            if 0 < gap <= MAX_GAP:
                pcm = bytes(2 * gap) + pcm
        self.expected = (stamp + samples) & 0xFFFFFFFF
        self.call.rx.put_nowait(pcm)

    async def send_forever(self):
        call, sequence, stamp, ssrc = self.call, secrets.randbelow(1 << 16), secrets.randbelow(1 << 32), secrets.token_bytes(4)
        clock = asyncio.get_running_loop()
        due = clock.time()
        while not call.closed:
            payload = bytes(call.out[:FRAME]).ljust(FRAME, SILENCE)
            del call.out[:FRAME]
            packet = bytes([0x80, 0x00]) + sequence.to_bytes(2, "big") + stamp.to_bytes(4, "big") + ssrc + payload
            self.transport.sendto(packet, call.remote_audio)
            sequence, stamp = (sequence + 1) & 0xFFFF, (stamp + FRAME) & 0xFFFFFFFF
            due += 0.02
            await asyncio.sleep(max(0.0, due - clock.time()))


class Call:
    def __init__(self, phone, request, addr, offer, tag):
        self.phone, self.request, self.addr, self.tag = phone, request, addr, tag
        self.call_id = request[1]["call-id"][0]
        self.contact = uri_host_port(request[1].get("contact", [""])[0], addr)
        self.remote_audio = (offer.host, offer.port)
        self.rx = asyncio.Queue()
        self.out = bytearray()              # mu-law waiting to be sent
        self.closed = False
        self.hung_up = asyncio.Event()      # the other side ended the call
        self.transport = None
        self.rtp_port = 0
        self.remote_to = None               # for a call we placed: the To header of the 200 OK (with the phone's tag)

    def play(self, pcm):
        """Queue 16-bit, 8 kHz samples to be sent."""
        self.out += audioop.lin2ulaw(pcm, 2)

    def cut(self):
        """Stop talking now."""
        self.out.clear()

    async def drained(self):
        while self.out and not self.closed:
            await asyncio.sleep(0.02)

    def hang_up(self):
        """Send BYE, once."""
        if not self.closed:
            self.phone.send_bye(self)
        self.close()

    def close(self):
        self.closed = True
        if self.transport:
            self.transport.close()
        self.phone.calls.pop(self.call_id, None)


class Phone(asyncio.DatagramProtocol):
    """Listens for SIP on one UDP port. `accept(call)` runs for each call that is answered."""

    def __init__(self, ip, port, accept, ready=None, log=print):
        self.ip, self.port, self.accept, self.ready, self.log = ip, port, accept, ready, log
        self.calls, self.transport = {}, None
        self.rtp_port = 40000
        self.phone_at = None                # where the softphone said it is (its REGISTER), to call it back
        self.answers = {}                   # call-id -> future of the reply to a call we placed

    def connection_made(self, transport):
        self.transport = transport

    # ---- messages

    def reply(self, request, code, reason, addr, tag=None, body="", extra=()):
        headers = request[1]
        to = headers["to"][0] + (f";tag={tag}" if tag and "tag=" not in headers["to"][0] else "")
        lines = [f"SIP/2.0 {code} {reason}", *(f"Via: {v}" for v in headers["via"]), f"From: {headers['from'][0]}",
                 f"To: {to}", f"Call-ID: {headers['call-id'][0]}", f"CSeq: {headers['cseq'][0]}", *extra,
                 *(["Content-Type: application/sdp"] if body else []), f"Content-Length: {len(body)}"]
        self.transport.sendto(("\r\n".join(lines) + "\r\n\r\n" + body).encode(), addr)

    def datagram_received(self, data, addr):
        message = parse(data)
        if message and message[0].startswith("SIP/2.0"):
            self.log(f"the phone answered: {message[0]}")
            return self.response(message, addr)
        if not message:
            return
        method = message[0].split(" ", 1)[0]
        needed = ("via", "from", "to", "call-id", "cseq")
        if any(name not in message[1] for name in needed):
            return
        contact = f"Contact: <sip:ava@{self.ip}:{self.port}>"
        if method == "REGISTER":
            said = uri_host_port(message[1].get("contact", [""])[0], addr)
            if (addr[0], addr[1]) != self.phone_at:
                self.log(f"the phone signed in from {addr[0]}:{addr[1]} (it says it is at {said[0]}:{said[1]})")
            self.phone_at = (addr[0], addr[1])      # where its packets really come from: that can be reached
            self.reply(message, 200, "OK", addr, "reg", extra=[f"Contact: <sip:x@{self.ip}>;expires=300"])
        elif method == "OPTIONS":
            self.reply(message, 200, "OK", addr, extra=["Allow: INVITE, ACK, CANCEL, BYE, OPTIONS"])
        elif method == "INVITE":
            asyncio.ensure_future(self.invite(message, addr, contact))
        elif method == "BYE":
            call = self.calls.get(message[1]["call-id"][0])
            self.reply(message, 200, "OK", addr)
            if call:
                call.hung_up.set()
                call.close()
        elif method == "CANCEL":
            self.reply(message, 200, "OK", addr)

    async def invite(self, request, addr, contact):
        call_id = request[1]["call-id"][0]
        if call_id in self.calls:                                    # the phone asked again: say it again
            call = self.calls[call_id]
            return self.reply(request, 200, "OK", addr, call.tag, answer_sdp(self.ip, call.rtp_port), [contact])
        offer = Offer(request[2])
        if (problem := offer.problem()):
            self.log(f"refused a call: {problem}")
            return self.reply(request, 488, "Not Acceptable Here", addr, secrets.token_hex(4),
                              extra=[f"Warning: 399 ava \"{problem}\""])
        if self.calls or (self.ready and not await self.ready()):
            busy = bool(self.calls)
            return self.reply(request, 486 if busy else 503, "Busy Here" if busy else "Service Unavailable", addr,
                              secrets.token_hex(4))
        tag = secrets.token_hex(4)
        self.reply(request, 180, "Ringing", addr, tag)
        call = Call(self, request, addr, offer, tag)
        self.calls[call_id] = call
        loop = asyncio.get_running_loop()
        for _ in range(100):                                          # the first free audio port
            self.rtp_port = 40000 + (self.rtp_port - 40000 + 2) % 1000
            try:
                call.transport, rtp = await loop.create_datagram_endpoint(
                    lambda: Rtp(call), local_addr=("0.0.0.0", self.rtp_port))
                break
            except OSError:
                continue
        else:
            self.calls.pop(call_id, None)
            return self.reply(request, 503, "Service Unavailable", addr, tag)
        call.rtp_port = self.rtp_port
        self.reply(request, 200, "OK", addr, tag, answer_sdp(self.ip, call.rtp_port), [contact])
        sender = asyncio.ensure_future(rtp.send_forever())
        try:
            await self.accept(call)
        finally:
            call.hang_up()
            sender.cancel()

    def response(self, message, addr):
        """A reply to something we sent: only the answer to a call we placed matters."""
        code = int(message[0].split(" ")[1]) if message[0].split(" ")[1:2] and message[0].split(" ")[1].isdigit() else 0
        wait = self.answers.get(message[1].get("call-id", [""])[0])
        if wait and not wait.done() and "INVITE" in message[1].get("cseq", [""])[0]:
            if code == 180 or code == 183:
                self.log("the phone is ringing")
            elif code >= 200:
                wait.set_result((code, message))

    async def open_audio(self, call):
        """Bind the call's audio port; returns the Rtp, or None if no port is free."""
        loop = asyncio.get_running_loop()
        for _ in range(100):
            self.rtp_port = 40000 + (self.rtp_port - 40000 + 2) % 1000
            try:
                call.transport, rtp = await loop.create_datagram_endpoint(
                    lambda: Rtp(call), local_addr=("0.0.0.0", self.rtp_port))
                call.rtp_port = self.rtp_port
                return rtp
            except OSError:
                continue
        return None

    def in_dialog(self, method, call, cseq):
        headers = call.request[1]
        return [f"{method} sip:{call.contact[0]}:{call.contact[1]} SIP/2.0",
                f"Via: SIP/2.0/UDP {self.ip}:{self.port};branch=z9hG4bK{secrets.token_hex(6)};rport", "Max-Forwards: 70",
                f"From: {headers['from'][0]}", f"To: {call.remote_to}", f"Call-ID: {call.call_id}", f"CSeq: {cseq}",
                f"Contact: <sip:ava@{self.ip}:{self.port}>", "Content-Length: 0"]

    async def dial(self, user="borrower", ring_s=40):
        """Ring the registered softphone. Returns the answered Call (audio running), or raises with the reason."""
        if not self.phone_at:
            raise RuntimeError("the phone has not logged in: open Linphone and keep it on screen")
        if self.calls:
            raise RuntimeError("a call is already going")
        host, port = self.phone_at
        call_id, tag, branch = secrets.token_hex(8), secrets.token_hex(4), "z9hG4bK" + secrets.token_hex(6)
        mine = f"<sip:ava@{self.ip}:{self.port}>;tag={tag}"
        theirs = f"<sip:{user}@{host}:{port}>"
        placeholder = ("INVITE", {"call-id": [call_id], "from": [mine], "to": [theirs]}, "")
        call = Call(self, placeholder, (host, port), Offer("m=audio 1 RTP/AVP 0\nc=IN IP4 0.0.0.0"), tag)
        call.contact, call.remote_to = (host, port), theirs
        rtp = await self.open_audio(call)
        if rtp is None:
            raise RuntimeError("no free audio port")
        body = answer_sdp(self.ip, call.rtp_port)
        lines = [f"INVITE sip:{user}@{host}:{port} SIP/2.0", f"Via: SIP/2.0/UDP {self.ip}:{self.port};branch={branch};rport",
                 "Max-Forwards: 70", f"From: {mine}", f"To: {theirs}", f"Call-ID: {call_id}", "CSeq: 1 INVITE",
                 f"Contact: <sip:ava@{self.ip}:{self.port}>", "Content-Type: application/sdp",
                 f"Content-Length: {len(body)}"]
        invite = ("\r\n".join(lines) + "\r\n\r\n" + body).encode()
        wait = self.answers[call_id] = asyncio.get_running_loop().create_future()
        self.calls[call_id] = call
        try:
            self.transport.sendto(invite, (host, port))
            for _ in range(ring_s):                                    # resend once a second: UDP may lose it
                try:
                    code, message = await asyncio.wait_for(asyncio.shield(wait), 1)
                    break
                except asyncio.TimeoutError:
                    self.transport.sendto(invite, (host, port))
            else:
                cancel = [f"CANCEL sip:{user}@{host}:{port} SIP/2.0", f"Via: SIP/2.0/UDP {self.ip}:{self.port};branch={branch};rport",
                          "Max-Forwards: 70", f"From: {mine}", f"To: {theirs}", f"Call-ID: {call_id}", "CSeq: 1 CANCEL",
                          "Content-Length: 0"]
                self.transport.sendto(("\r\n".join(cancel) + "\r\n\r\n").encode(), (host, port))
                raise RuntimeError("nobody picked up")
            if code != 200:
                raise RuntimeError(f"the phone refused ({code})")
            call.remote_to = message[1]["to"][0]
            offer = Offer(message[2])
            if (problem := offer.problem()):
                self.transport.sendto(("\r\n".join(self.in_dialog("ACK", call, "1 ACK"))
                                       + "\r\n\r\n").encode(), (host, port))
                call.hang_up()
                raise RuntimeError(problem)
            call.remote_audio = (offer.host, offer.port)
            self.transport.sendto(("\r\n".join(self.in_dialog("ACK", call, "1 ACK")) + "\r\n\r\n").encode(), (host, port))
        except BaseException:
            call.close()
            raise
        finally:
            self.answers.pop(call_id, None)
        call.sender = asyncio.ensure_future(rtp.send_forever())
        return call

    def send_bye(self, call):
        if call.remote_to:                                    # a call we placed
            lines = self.in_dialog("BYE", call, "2 BYE")
            self.transport.sendto(("\r\n".join(lines) + "\r\n\r\n").encode(), call.contact)
            return
        headers = call.request[1]
        lines = [f"BYE sip:{call.contact[0]}:{call.contact[1]} SIP/2.0",
                 f"Via: SIP/2.0/UDP {self.ip}:{self.port};branch=z9hG4bK{secrets.token_hex(6)};rport",
                 "Max-Forwards: 70", f"From: {headers['to'][0]};tag={call.tag}", f"To: {headers['from'][0]}",
                 f"Call-ID: {call.call_id}", "CSeq: 1 BYE", f"Contact: <sip:ava@{self.ip}:{self.port}>",
                 "Content-Length: 0"]
        self.transport.sendto(("\r\n".join(lines) + "\r\n\r\n").encode(), call.contact)


def own_address():
    """This machine's address on the network the phone is on."""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("192.0.2.1", 9))          # nothing is sent: it only picks the route
            return s.getsockname()[0]
        except OSError:
            return os.environ.get("PHONE_IP", "127.0.0.1")
