# Operator experience: planning notes

Started 27 Dec 2026 from Rob's paper sketch. Nothing here has been built except the click-through
mockup in `scratch/mockup.html`. The modem and coding work in `explore/` and `native/` belongs to
another session, and these notes do not change it.

**Settled by Rob so far:** one active panel that the left bar fills; a transmitter control that
either lets the software transmit or queues messages, with the program starting on Hold; mail
organized by recipient with waiting messages marked. Everything else is a proposal.

## Recommendation

Make conversations feel like text messages, and borrow only the sidebar from Slack.

- **Texting fits what the radio does.** A message arrives whole or not at all, each one gets a
  real delivery tick (the other radio's "done"), and people take turns.
- **Slack promises things the radio cannot keep.** It implies everyone is always connected, shows
  who is typing, lets you edit and thread, and syncs history. None of that survives on HF.
- **Slack's sidebar is still the right way to get around.** Groups of conversations down the left,
  bold for unread, a count badge.
- **Channels use the group-text form.** Bubbles with the sender's callsign above each one.

The mockup has a switch between the two looks so you can judge with your own eyes.

## What the radio forces on the design

These are the places where the screen has to tell the truth about HF, where an internet chat app
would not need to.

| Fact | Where it comes from | What the operator sees |
|---|---|---|
| One radio, and it is deaf while sending | log 2026-12-26.77188434 | One radio bar for all chats. It turns red while sending and says "not hearing anyone". The waterfall goes grey for those seconds. |
| Three chats share one transmitter | follows from the above | Messages queue. Each shows "Next to go", "Sending", "Listening for N4XAR's OK". |
| "Done" is a real receipt from the other radio | log 2026-12-27.50135812 | "✓ Delivered" only when "done" was heard. Otherwise "No answer", never a tick. |
| No text until a whole message decodes | log 2026-12-26.77188434 | No typing indicator. The best available is "Hearing a signal, probably N4XAR…", from the finder. |
| Weak signals take longer | log 2026-12-28.00047143 | Signal in words (strong, fair, weak) and "About 1.6 s on the air" under the box before you send. |
| Nothing is private; encryption is not allowed | HANDOFF.md section 6 | "Anyone listening can read this" under every message box. The group is called "Direct", not "DMs" or "Private". |
| Your radio transmits by itself to say "done" | log 2026-12-27.50135812 | The bar says "Telling N4XAR it arrived" for that second. Hold prevents it, at a cost: see "The transmitter switch". |
| Sending while someone is sending to you loses their message | no joining partway, log 2026-12-27.75911895 | Your message waits while a signal is coming in: "Waiting until the signal coming in is finished", with a "Send now" override. |

**How fast it should feel.** A 100-character message needs about 1.6 s of signal on a fair path
(-6 dB) and 0.8 s on a strong one (0 dB). The pause to hear "done" is about 1.5 s. So Enter to tick
is about 3 s on a fair path, if "done" is heard at the first pause. That sum is mine, not a
measurement. On a weak path (-12 dB) it is nearer 5 s, more if a second stretch is needed.

## The screen

Kept from the sketch: sidebar on the left, waterfall across the top, up to three panels side by side
below it, the transmit window drawn on the waterfall, and the two switches.

| Part | What it does | Changed from the sketch |
|---|---|---|
| Sidebar | Chooses what the active panel shows. Mail, Direct, Calling now, Channels, Bulletins | Reordered so what is addressed to you comes first. "CQs" became "Calling now", with how long ago each was heard. |
| Whole-band strip | Thin strip of the entire band, with a box showing the part you are zoomed on. Click to move. | New. The receiver reads the whole band, so the screen should show it. |
| Waterfall | About 12 kHz around your transmit spot. Each signal that decodes gets a callsign label in its chat's colour. Click a label to open that chat. | The labels are new. They turn the waterfall into a map of who is on. |
| Transmit spot | A 500 Hz bracket marked "You". The software picks a clear spot. Drag it to pick your own; a button then offers to hand the choice back. It turns red while sending and says "In use" if something is already there. | Same idea as "Transmit window". |
| Radio bar | The transmitter switch, one line saying what the radio is doing now, and the network switch | The sketch's Auto/Manual switch became On/Hold. The status line is new. |
| Panels | One, two or three, set by the operator; two to start. One is active. See below. | Each panel has its own message box. The sketch had one shared box, which leaves doubt about which chat you are typing into. |

Below about 1,080 pixels wide only one chat shows at a time. On a phone-width screen the sidebar
becomes a strip across the top. Neither small layout has had real design attention.

### One active panel

Rob's idea, 27 Dec 2026, after trying the first mockup: three panels felt like too much, and it was
not obvious how to control any one of them. The first version chose a panel for you when you clicked
a name. Now you choose.

- **One panel is active.** It has a filled header, a coloured outline and the word "Active". The
  others are plain and their message boxes are faded.
- **Click a panel to make it active. Click a name on the left to show it there.** The sidebar says
  so: "Names below open in panel 1".
- **Each panel has a number and a colour.** The same numbered chip sits beside its conversation in
  the sidebar, and its signals on the waterfall carry the same colour.
- **A name that is already showing** makes that panel active, so the same conversation is never in
  two panels. Rob noted that a duplicate would be possible but not useful.
- **The software never changes a panel in use.** An answer to your CQ goes into an empty panel if
  there is one. Otherwise it waits in the sidebar as unread.
- **Drafts are kept.** Replace a half-written message and the sidebar shows "draft" by that name.
- **Fewer panels** never drops the active one.

### The transmitter switch

Rob, 27 Dec 2026: prominent control over the transmitter. Normally the software transmits when it is
ready, but he wants to be able to make messages queue until he allows transmission.

One large switch at the left of the radio bar, with two positions:

| | On | Hold |
|---|---|---|
| Messages, CQ, mail checks | Go out as soon as the frequency allows | Wait in a visible list |
| "Done" for a message you receive | Sent at once | Not sent |
| Message button says | Send | Queue |
| Bar colour | Plain; red while sending | Amber |
| Bracket on the waterfall | Solid, "You" | Dashed, "Held" |

- **Two labelled positions, not a "Transmit enabled" button.** A single button leaves you guessing
  whether the words describe the state now or what a click will do.
- **Hold is also the stop button.** While sending, that half reads "Stop (Esc)". Esc works at any
  time. The message that was cut off goes back to the front of the queue, so stopping loses nothing.
- **While held, the bar lists what is waiting** and about how long it takes to send. Click an item to
  take it back; a message returns to its box for editing.
- **Two ways to release:** switch to On and stay on, or "Send these 3, then hold again".
- **The cost of Hold:** your radio cannot say "done" either. The other station keeps sending and ends
  with "No answer", although you have the text. The chat says "N4XAR has not been told it arrived".
  Old "done"s are dropped, not queued, because by then nobody is listening for them.

**The program always starts on Hold** (Rob, 27 Dec 2026), so opening it never keys a radio, for
example one with no antenna connected.

### What the delivery tick means

Rob likes the ticks. They rest on the protocol's "done", a 1 s signal made from the receiving
station's callsign and the message itself (log 2026-12-27.50135812).

- **"✓ Delivered" means their radio decoded the whole message.** It does not mean a person has read
  it, so the word is never "Read". A true read receipt would cost another transmission.
- **"No answer" does not prove it failed.** They may have the text while their "done" was lost, or
  their transmitter is on Hold.
- **Direct messages only.** Channels, bulletins and CQ have no "done" designed.

## Kinds of conversation

| Kind | Who it reaches | Delivery tick | State of the protocol |
|---|---|---|---|
| Direct | One station, though anyone can read it | Yes, from their radio's "done" | Built in simulation |
| Mail | One person, usually with no callsign, reached through the network by text message or email | Yes, in two steps: the network has it, then sent on | The founding idea; multi-station sending and the network itself are not built |
| Calling now (CQ) | Anyone | None; a CQ has no known receiver | Not designed |
| Channels | Everyone following a topic | None; "done" for broadcasts was left for later | Not designed |
| Bulletins | Everyone, read only | None | Not designed |

**Mail is where this system is unlike any other**, so the mockup makes it visible: press "Check
now" and three labelled stations light up on the waterfall at once, with a count of messages in.

### Mail is organized by person

Rob, 27 Dec 2026: mail should look like the other groups on the left, one row per recipient.
Recipients will mostly have no callsign. The usual path is that the network delivers an email or a
text message to them, and they can reply. Recipients are set up elsewhere in the product; that setup
is not designed or mocked up yet, on purpose.

- **Each person is a row and an ordinary conversation,** the same as Direct. The row says "text" or
  "email".
- **Two different marks for waiting messages.** An outlined "2 waiting" means the network holds them
  and they are not here yet. A solid "2" means they are here and unread.
- **The radio cannot know what is waiting until it asks.** So the group says when it last asked
  ("Checked 7:50 PM"), and an unmarked row means "nothing as of then".
- **A check has two parts:** a short list of who has written, then the messages from several
  stations at once.
- **Your messages get two ticks in turn.** "The network has it" when a network station says "done".
  "Sent on as a text message" is learned at the next check. Neither means the person has read it.

Things to settle when the setup is designed:
- **Phone numbers and addresses should stay off the air.** Set them up over the internet beforehand;
  on the air use a short number for each person.
- **Replies are broadcast in the clear,** and the person replying may not know that. The text or
  email they get should say so.
- **Only people you have set up should reach you,** or spam costs airtime.
- **Long emails.** Fetch everything, or list sender and size first and let the operator choose?
- **Rules on messages for non-hams** (third-party traffic, 47 CFR 97.115, and forbidden content,
  97.113). From memory: allowed within the US, limited by agreement with other countries, and no
  business traffic. Check before designing further.
- **A ham's mail.** If N4XAR leaves you mail through the network, I suggest it appears in the Direct
  conversation with N4XAR, so each person has one row.

**A direct message that gets no answer** offers three ways on: try again, hold it until that
station is next heard, or leave it with the network as mail. The third joins the two halves of the
system: a failed chat becomes mail with one click.

## What this asks of the protocol

For the other session to weigh when the time comes. I have read the log for these, not the current
code, so some may already be handled.

1. **Who sent it and who it is for, in every message.** The screen cannot file a message into a chat
   without it, and the rules need station identification anyway. As of 26 Dec the signal carried no
   callsign.
2. **What kind of message it is:** direct, CQ, channel (and which topic), bulletin or mail.
3. **A CQ of fixed length,** since nobody can say "done" to it.
4. **An early "someone is sending here" event** from the finder, with the frequency. The Rust
   receiver notices strong short signals after 0.6-1.0 s, which is soon enough.
5. **A rule for both pressing Enter at once.** Holding my message while I hear a signal makes this
   rarer. It does not remove it.
6. **A sign that the two ends differ.** Today a different `model.bin` or `qso.txt` gives nonsense
   with no warning. The screen needs to say "Cannot read this, sent by a different version" instead.
7. **For mail:** a short number for each recipient, a list of who has messages waiting and how many,
   and what became of messages sent earlier.
8. **How much more is needed,** if the receiver can estimate it, so mail can show progress.

## Open questions for Rob

1. **Bubbles or rows?** I recommend bubbles. Try the switch in the mockup.
2. **What did "Network response" mean on your sketch?** I read it as consent: networked stations
   may transmit to me. That would also be the query the rules require before an unattended station
   answers outside the automatic segments. The other reading is that my station answers the
   network automatically.
3. **What is a channel on the air?** A topic tag inside each message, on any frequency, or a
   frequency people park on? I lean to the tag, because the receiver reads the whole band anyway.
4. **Which screen comes first?** A desk with a large monitor, or a Pi with a small screen in the
   field? Three chats side by side only suits the first.
5. **What hardware does the operator have?** I assumed a wideband receiver for the waterfall and a
   transceiver the software can retune, so the transmit spot can be dragged anywhere. With only a
   transceiver the waterfall is about 3 kHz wide and the whole-band strip goes away.
6. **What happens when the operator walks away?** With the switch On, the radio would still transmit "done" by itself.
   An "I'm here" switch with a timeout was proposed in HANDOFF.md and never settled.

## Ideas not in the mockup

- **Everything heard.** The receiver decodes the whole band, and nothing is private, so a feed of
  every message heard is possible. Good for finding people; needs thought about how it feels.
- **Heard list.** Every station decoded lately, with how long ago and how strong, whether or not it
  was talking to you. This is the honest replacement for Slack's green dots.
- **Sounds** for a message arriving and for a delivery tick, so the operator need not watch.
- **Airtime used today,** for operators running on a battery.
- **Prior art to look at:** VarAC (chat, CQ, beacons and stored mail over VARA) and JS8Call (band
  activity feed, directed messages, relaying). From memory, not looked up in this session.

## The mockup

`scratch/mockup.html` is one file with no dependencies. Open it in a browser. Everything is
simulated: no radio, no modem, no network.

- **Real:** the seconds-on-air estimate, taken from the table in log entry 2026-12-28.00047143.
- **Invented:** everything else, including the chance that "done" is heard (80% per pause), the
  replies, the mail and the band activity.
- **Callsigns:** K4KPI is Rob's. The others use suffixes beginning with X, which are not given to
  amateurs.
- **To try:** switch the transmitter On first, then type in a chat and press Enter; press Esc while the bar is red; switch
  to Hold, queue a few things and release them; "Check now" under
  Mail, then open Mom, reply, and check again; "Call CQ"; click KA1XSV (an old CQ) and say hello to see "No answer"; drag the "You"
  bracket; click the thin strip at the top; the 1, 2, 3 panel switch; Alt+1, 2, 3 to move between
  panels.

`uv run ux/scratch/check_mockup.py` clicks through it in headless Chrome, all checks at once, in
about 35 s. Add a check's name to run only that one.

Checked on 27 Dec 2026 in headless Chrome: every flow in the "to try" list ran with no script
errors, and the layout fits at 1440x900, 1280x620, 900x700 and 400x800. Not checked: Safari,
Firefox, a touch screen, a screen reader.
