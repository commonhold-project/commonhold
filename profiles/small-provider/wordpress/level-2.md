# Level 2 for WordPress

A third plugin, for [level 2](../profile.md#level-2) of the profile: an agent books an appointment for a person, who pays on site. It can also look up and cancel what it booked.

**Use it only on a test website.** The plugin exists to find out whether level 2 works. It creates real bookings in the booking plugin, and that can send messages.

## Use

It needs what [level 1](level-1.md#use) needs, with version 0.2.0 or later of the plugin for level 1.

1. Set up level 1. LatePoint has to recognise customers by their email address, which is its default, and not by their telephone number.
2. Copy the folder [`commonhold-level-2`](commonhold-level-2/) to `wp-content/plugins/` and activate the plugin.
3. Tick the first box under **Settings → Bookings by agents**. The second box, that every booking needs approval, is ticked already.

The endpoint of level 1 then has three more tools, and the website has a file at `/.well-known/usp` that says how an agent proves who it is.

## What agents can do

The tools follow the [Universal Scheduling Protocol](https://github.com/wix/universal-scheduling-protocol) (USP), version 2026-08-20.

| Tool | What it does | What the agent has to prove |
|---|---|---|
| `usp_bookings_create` | Books a free time | That it has a key |
| `usp_bookings_get` | Returns a booking with its present status | That it has the same key and the credential of this booking |
| `usp_bookings_cancel` | Cancels a booking, if LatePoint's rules for customers allow it | The same |

There is no account and no registration. The agent makes an Ed25519 key and signs every request with it (`platform_key_pop` in USP). The answer to a booking contains a credential for this one booking, which works only together with the same key.

The key shows that two requests come from the same agent. It does not show who that is, or whether the person exists and agreed.

## What it does

- **Double bookings.** It takes a lock in the database, checks the time again with LatePoint's own check, and only then books. LatePoint's own form takes the same lock.
- **Approval.** A booking waits until the provider approves it. The time is kept free until then, in LatePoint's own form too. After 48 hours without an answer, or when the appointment begins, the booking is cancelled.
- **Limits.** One key can have three bookings that are not over, and all agents together can make ten an hour. The filter `commonhold_level_2_limits` changes this.
- **Repeated requests.** With the same `idempotency_key` an agent gets the same answer again and no second booking. A proof works only once.
- **Earlier customers.** The answer to a booking is the same whether or not the email address belongs to an earlier customer, and what LatePoint knows about them is not changed. The provider sees in the comment of the order which name was given.
- **Comment.** The comment also says that an agent booked, and which address it gave for itself.
- **Refusals.** It refuses every service as long as LatePoint accepts only online payment, services at the customer's home, and bookings for several people.

It stores the name, email address and telephone number of the person with the booking until a month after the appointment, and the answer to a booking, with the credential, for 25 hours. Uninstalling it removes this. The bookings stay in LatePoint.

## What it does not do

- **Prevent false bookings.** An agent can make a new key at any time. Approval and the limits only make the damage smaller. One caller can also use up the limit for everybody.
- **Check the email address.** LatePoint may send messages to whatever address is given.
- **Give the agent a link to manage the booking.** LatePoint has a page for this, but it also shows what is stored about the customer. The provider can let LatePoint send the link to the customer.
- **Make sure that the person agreed.** The description of the tool asks the agent to show service, time, price and rules first. Nothing checks that it did.
- **The whole of USP.** Moving and changing a booking, reserving a time and online payment are missing. An implementation that offers only part of the tools does not conform to USP as a whole.
- **End the credential with the booking.** USP asks for this in section 10.1.6. The plugin keeps it usable until the appointment, because the agent could otherwise not see that the provider refused the booking.
- **Fetch the agent's profile.** USP says that a business does so. The plugin only checks that the address starts with `https://` and stays the same for a key, because the content proves nothing about the caller.
- **Follow a booking that the provider moves to a later day.** The agent sees the new time, but its credential still ends with the first one.

## Other booking plugins

Another plugin can take the bookings through the filter `commonhold_level_2_source`. It returns an array with the functions `book`, `read` and `cancel`, as [`latepoint.php`](commonhold-level-2/latepoint.php) describes them. It has to check itself whether a time is free.

## Tests

`php test-level-2.php` tests everything that does not need WordPress; the workflow runs it with PHP 7.4 and 8.3. With the folder `tests/vectors/pop` of the USP repository as an argument, it also runs the test cases of USP for proofs.

On 2026-12-30 the plugin was run by hand in WordPress 7.2 with PHP 8.3, MariaDB 11, MCP Adapter 0.7.4 and LatePoint 5.7.13, with invented data and an agent written for the test:

- USP has 11 test cases for proofs, read at commit `c941ac7`. Ten gave the expected result without WordPress. The other one, a proof that is sent twice, needs the database; it was tried on the website with a proof made for the test.
- Booking, looking up and cancelling worked without an account. The answers and the file matched the schemas of USP.
- Refused were: another key with a stolen credential, a credential without a proof, a repeated or old proof, one for another website, and arguments that were changed after signing.
- A new and an earlier customer got the same answer, also when LatePoint requires a telephone number and none was given. How long the answers take was not compared.
- Eight agents asked for the same time at the same moment, six times. There was always one booking.
- An agent and the functions behind LatePoint's form booked the same time at the same moment, ten times. There was always one booking.
- For comparison, the functions behind LatePoint's form booked against each other, ten times. With the plugin switched off, both bookings were accepted every time. They were called directly and not through the form in a browser.
- The [check of level 1](../README.md#checking-level-1) found no errors. It gave the warning `other-tools` for the two tools that change something, as it should.
- The [check of level 2](../README.md#checking-level-2), which was written after the plugin, found no errors and gave no warnings.

It has not been tried on a public website, with an AI assistant, with online payment switched on, with another database, or together with caching and security plugins. Two searches found no assistant that makes these proofs. The program around the model has to add them, not the model.
