# Spec: collections-domain, V1

Shared rules: [capability-map.md](capability-map.md). Depends on `call-contract`.

## Objective
Every screen is about collecting overdue loans, not general bank support.

## Data
A **borrower** has: name, language, city, consent status, loans (type, EMI, overdue amount, days past due),
restructuring options, past contacts with state, and a vulnerability flag.

A **promise-to-pay** has: borrower, amount, due date, captured at (call, second), borrower state when said,
status (open, kept, broken, needs human), and credibility: always "not attempted".
A promise said in a latched or resigned state is "needs human", never a firm promise.

**Replay calls** (about 6): cooperative, angry then calm, distressed, resigned, red flag (sudden calm
after anger), and the withdrawn "haan ji". Hindi or Indian-English with English alongside. All fictional.

## Pages

| Page | Content |
|---|---|
| Home | Live calls with state and latch, needs-human count, promises due, calls by state. Figures come from the app's data; any that cannot are marked "sample" |
| Promises (`/tickets`) | Replaces Open tickets. Table and board by due status; detail with state at capture and transcript excerpt; mark kept or broken |
| Borrower (`/account/[id]`) | Loans and overdue, restructuring options, promises, contact and state history, vulnerability flag, consent |

- Each call header shows the consent notice ("voice analysed for state, with consent").
- A vulnerable borrower shows no pressure option on any page, including "Call".
- The decorative header search box is removed.
- Suggested lines become collections lines: listen first (angry), offer a date or extension (stressed),
  no payment ask (distressed, resigned).

## Success criteria
1. No card, loan application, wire, mortgage or estate content remains.
2. A promise captured on a replay call appears on Promises and on the borrower's page.
3. Every promise shows "credibility: not attempted".
4. Amounts are in rupees; no US phone, city or SSN text remains.
