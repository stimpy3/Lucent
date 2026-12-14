"""The phone's SIP and audio pieces, with no network."""
import argparse
import asyncio
import audioop

import httpx
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.ava import Ava
from test_ava import Voice, detector, hear
from phone.__main__ import serve_rings
from phone.sip import Call, Offer, Phone, Rtp, answer_sdp, parse, uri_host_port

OFFER = "v=0\r\nc=IN IP4 192.168.29.6\r\nm=audio 55901 RTP/AVP 96 0 8 101\r\na=rtpmap:0 PCMU/8000\r\n"


def test_an_offer_says_where_to_send_and_what_we_can_take():
    offer = Offer(OFFER)
    assert (offer.host, offer.port, offer.problem()) == ("192.168.29.6", 55901, None)


@pytest.mark.parametrize("sdp,word", [
    (OFFER.replace("RTP/AVP", "RTP/SAVP"), "encryption"),
    (OFFER.replace("96 0 8 101", "96 8"), "mu-law"),
    ("v=0\r\n", "no audio"),
])
def test_an_offer_we_cannot_take_says_why(sdp, word):
    assert word in Offer(sdp).problem()


def test_the_answer_offers_one_codec_on_our_port():
    sdp = answer_sdp("10.0.0.2", 40002)
    assert "m=audio 40002 RTP/AVP 0\r\n" in sdp and "c=IN IP4 10.0.0.2" in sdp


def test_a_message_splits_into_line_headers_and_body():
    start, headers, body = parse(b"INVITE sip:ava@x SIP/2.0\r\nVia: a\r\nVia: b\r\nCall-ID: 7\r\n\r\nhello")
    assert start.startswith("INVITE") and headers["via"] == ["a", "b"] and headers["call-id"] == ["7"] and body == "hello"


def test_a_contact_gives_its_host_and_port():
    assert uri_host_port("<sip:borrower@192.168.29.6:58960;transport=udp>;+x=y", None) == ("192.168.29.6", 58960)
    assert uri_host_port("", ("1.2.3.4", 9)) == ("1.2.3.4", 9)


class Sent:
    def __init__(self):
        self.packets = []

    def sendto(self, data, addr):
        self.packets.append((data, addr))


def a_call(loop_phone=None):
    request = ("INVITE", {"call-id": ["c1"], "contact": ["<sip:b@1.1.1.1:5>"], "to": ["<sip:ava@x>"],
                          "from": ["<sip:b@x>;tag=q"], "via": ["SIP/2.0/UDP 1.1.1.1:5"], "cseq": ["1 INVITE"]}, "")
    return Call(loop_phone, request, ("1.1.1.1", 5), Offer(OFFER), "t1")


def rtp(stamp, pcm):
    return bytes([0x80, 0, 0, 1]) + stamp.to_bytes(4, "big") + bytes(4) + audioop.lin2ulaw(pcm, 2)


def test_audio_in_is_16_bit_and_a_lost_packet_becomes_silence():
    async def run():
        call = a_call()
        audio = Rtp(call)
        loud = (b"\x00\x20" * 160)
        audio.datagram_received(rtp(0, loud), None)
        audio.datagram_received(rtp(320, loud), None)           # the packet for 160..319 never came
        return [call.rx.get_nowait() for _ in range(2)]

    first, second = asyncio.run(run())
    assert len(first) == 320                                     # 160 samples of 16 bits
    assert len(second) == 640 and second[:320] == bytes(320)     # a hole of 160 samples, then the audio


def test_a_late_or_repeated_packet_is_dropped():
    async def run():
        call = a_call()
        audio = Rtp(call)
        audio.datagram_received(rtp(320, b"\x00\x20" * 160), None)
        audio.datagram_received(rtp(0, b"\x00\x20" * 160), None)
        return call.rx.qsize()

    assert asyncio.run(run()) == 1


def test_a_register_is_accepted_so_a_softphone_can_log_in():
    async def run():
        phone, sent = Phone("10.0.0.2", 5090, None), Sent()
        phone.transport = sent
        phone.datagram_received(b"REGISTER sip:x SIP/2.0\r\nVia: SIP/2.0/UDP 1.1.1.1:5\r\nFrom: <sip:b@x>;tag=1\r\n"
                                b"To: <sip:b@x>\r\nCall-ID: r\r\nCSeq: 1 REGISTER\r\n\r\n", ("1.1.1.1", 5))
        return sent.packets

    (data, addr), = asyncio.run(run())
    assert data.startswith(b"SIP/2.0 200 OK") and b"tag=reg" in data and addr == ("1.1.1.1", 5)


def test_what_we_play_goes_out_as_mu_law_and_stops_when_cut():
    call = a_call()
    call.play(b"\x00\x20" * 160)
    assert len(call.out) == 160
    call.cut()
    assert not call.out


def test_talking_over_ava_needs_a_run_of_loud_frames_not_a_click():
    from phone.barge import Interruption
    ear, loud, quiet = Interruption(rms=900, frames=3), b"\x00\x20" * 160, bytes(320)
    assert [ear.hear(f) for f in (loud, loud, quiet, loud, loud)] == [False] * 5       # a gap starts the count again
    ear.reset()
    assert [ear.hear(f) for f in (loud, loud, loud)] == [False, False, True]
    ear.reset()
    assert ear.hear(loud) is False


def test_ava_can_ring_a_phone_that_logged_in():
    """A fake softphone logs in, is rung, answers, gets an ACK, and hears Ava hang up."""
    async def run():
        loop = asyncio.get_running_loop()
        seen = []

        class Softphone(asyncio.DatagramProtocol):
            def connection_made(self, transport):
                self.t = transport

            def datagram_received(self, data, addr):
                start, h, body = parse(data)
                seen.append(start.split(" ")[0])
                if start.startswith("INVITE"):
                    reply = ["SIP/2.0 200 OK", *(f"Via: {v}" for v in h["via"]), f"From: {h['from'][0]}",
                             f"To: {h['to'][0]};tag=zz", f"Call-ID: {h['call-id'][0]}", f"CSeq: {h['cseq'][0]}",
                             "Content-Type: application/sdp"]
                    sdp = OFFER.replace("192.168.29.6", "127.0.0.1")
                    self.t.sendto(("\r\n".join(reply) + f"\r\nContent-Length: {len(sdp)}\r\n\r\n" + sdp).encode(), addr)
                elif start.startswith("BYE"):
                    self.t.sendto(("SIP/2.0 200 OK\r\n" + "\r\n".join(f"Via: {v}" for v in h["via"]) + "\r\n"
                                   f"Call-ID: {h['call-id'][0]}\r\nCSeq: {h['cseq'][0]}\r\n\r\n").encode(), addr)

        _, phone = await loop.create_datagram_endpoint(lambda: Phone("127.0.0.1", 0, None), local_addr=("127.0.0.1", 0))
        port = phone.transport.get_extra_info("sockname")[1]
        phone.port = port
        soft, _ = await loop.create_datagram_endpoint(Softphone, local_addr=("127.0.0.1", 0))
        soft_port = soft.get_extra_info("sockname")[1]
        with pytest.raises(RuntimeError, match="logged in"):
            await phone.dial()
        register = (f"REGISTER sip:x SIP/2.0\r\nVia: SIP/2.0/UDP 127.0.0.1:{soft_port}\r\nFrom: <sip:b@x>;tag=1\r\n"
                    f"To: <sip:b@x>\r\nCall-ID: r1\r\nCSeq: 1 REGISTER\r\nContact: <sip:b@127.0.0.1:{soft_port}>\r\n\r\n")
        soft.sendto(register.encode(), ("127.0.0.1", port))
        for _ in range(50):
            if phone.phone_at:
                break
            await asyncio.sleep(0.02)
        call = await phone.dial()
        assert call.remote_audio == ("127.0.0.1", 55901) and call.rtp_port
        call.hang_up()
        await asyncio.sleep(0.1)
        call.sender.cancel()
        soft.close()
        phone.transport.close()
        return seen, call.closed

    seen, closed = asyncio.run(run())
    seen = [m for m in seen if m != "SIP/2.0"]
    assert seen[:2] == ["INVITE", "ACK"] and "BYE" in seen and closed


def test_the_call_button_rings_only_a_waiting_logged_in_phone():
    client = TestClient(create_app(detector(), store=None))
    ask = {"borrower": None, "lang": "hi"}
    assert client.post("/phone/ring", json=ask).json() == {"ringing": False}          # no phone program
    client.post("/phone/next", json={"logged_in": False, "busy": False})
    assert "Linphone" in client.post("/phone/ring", json=ask).json()["error"]
    client.post("/phone/next", json={"logged_in": True, "busy": False})
    assert client.post("/phone/ring", json=ask).json() == {"ringing": True}
    assert client.post("/phone/ring", json=ask).status_code == 409                    # pressed twice
    waiting = {"logged_in": True, "busy": False}
    assert client.post("/phone/next", json=waiting).json() == {"ring": ask}
    assert client.post("/phone/next", json=waiting).json() == {"ring": None}          # taken once


def test_the_phone_program_dials_when_asked():
    async def run():
        placed = []

        class Answered:
            sender = type("T", (), {"cancel": lambda self: None})()

            def hang_up(self):
                placed.append("hung up")

        class Softphone:
            calls, phone_at = {}, ("1.1.1.1", 5)

            async def dial(self):
                return Answered()

        async def place(call, chosen):
            placed.append((chosen.lang, chosen.borrower))

        app = create_app(detector(), store=None)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as http:
            args = argparse.Namespace(borrower=None)
            job = asyncio.ensure_future(serve_rings(http, Softphone(), args, place, lambda text: None, every_s=0.01))
            await asyncio.sleep(0.1)
            assert (await http.post("/phone/ring", json={"lang": "hi"})).json() == {"ringing": True}
            await asyncio.sleep(0.2)
            job.cancel()
        return placed

    assert asyncio.run(run()) == [("hi", None), "hung up"]


def test_lucent_ring_0_keeps_the_call_in_the_browser(monkeypatch):
    client = TestClient(create_app(detector(), store=None))
    client.post("/phone/next", json={"logged_in": True, "busy": False})
    monkeypatch.setenv("LUCENT_RING", "0")
    assert client.post("/phone/ring", json={}).json() == {"ringing": False}


@pytest.fixture(autouse=True)
def the_phone_is_on(monkeypatch):
    monkeypatch.setenv("LUCENT_RING", "1")       # whatever this machine's .env says


def test_the_talk_page_can_follow_a_phone_call():
    det = detector()
    client = TestClient(create_app(det, store=None, ava=Ava(Voice(("stop", "person")))))
    info = client.post("/calls", params={"lang": "en", "phone": 1}).json()
    hear(client, info["id"], det, 1)
    client.post(f"/calls/{info['id']}/reply")
    news = client.get(f"/calls/{info['id']}/follow").json()
    assert news["records"] and news["lines"] and news["flow"] and not news["ended"] and news["report"] is None
    client.post(f"/calls/{info['id']}/stop")
    assert client.get(f"/calls/{info['id']}/follow").json()["report"]


def test_the_phone_reports_that_ava_was_cut_off():
    import asyncio
    from types import SimpleNamespace

    from phone.__main__ import Talk

    async def run():
        call = SimpleNamespace(rx=asyncio.Queue(), closed=False, cut=lambda: None)
        args = SimpleNamespace(barge_in=True, barge_rms=900)
        talk = Talk(call, None, args, lambda text: None, None)
        posted = []

        async def post(path, **kwargs):
            posted.append(path)
            talk.over = True            # one report is all this test needs

        talk.post = post
        talk.mute = talk.talking = True             # Ava is saying an ordinary line
        for _ in range(20):                         # 0.4 s of a loud caller
            call.rx.put_nowait(b"\x00\x20" * 160)
        await asyncio.wait_for(talk.listen(), 5)
        return posted

    assert asyncio.run(run()) == ["interrupted"]
