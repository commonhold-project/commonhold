# Level 1 for WordPress

A second plugin, for [level 1](../profile.md#level-1) of the small-provider profile. Agents can ask which services a provider offers and when it has time. They cannot book or change anything with it. The answers come from the booking plugin that the provider already uses.

It is a version for trying out. It is not in the WordPress plugin directory. The profile and the protocol that it uses are drafts, so it can change.

## Use

It needs WordPress 6.9 or later, the [plugin for level 0](README.md), the official [MCP Adapter](https://wordpress.org/plugins/mcp-adapter/) and the booking plugin [LatePoint](https://wordpress.org/plugins/latepoint/).

1. Publish the description of [level 0](README.md#use).
2. In the settings of LatePoint, switch on its Abilities API. The switches for editing and deleting are not needed.
3. Copy the folder [`commonhold-level-1`](commonhold-level-1/) to `wp-content/plugins/` and activate the plugin.
4. Tick the box under **Settings → Questions of agents**. The page says what is still missing.

The endpoint is then at `/wp-json/commonhold/v1/appointments`. The catalogue of level 0 gets an entry that leads to it.

## What agents can ask

The tools and their answers follow the [Universal Scheduling Protocol](https://github.com/wix/universal-scheduling-protocol) (USP), version 2026-08-20.

| Tool | Answer |
|---|---|
| `usp_services_list`, `usp_services_get`, `usp_services_lookup` | Services with duration, price, and the rules for cancelling, confirming and paying |
| `usp_availability_query` | Free times for one service, for at most seven days at a time |

## What it does

- It shows only services that customers see in LatePoint, and the same free times as LatePoint's own booking form.
- It gives a number for each member of staff, not the name. Nothing about customers or bookings is given.
- It answers MCP clients with the revisions 2026-07-28, 2025-11-25 and 2025-06-18, also when they leave out the header with the revision, and stores no sessions.
- It answers at most 120 requests a minute from all clients together. It stores the number of requests, not who sent them.
- It refuses requests from the pages of other websites, as MCP requires.
- It does not call a service free of charge when LatePoint has no price for it. The price is then marked as variable.
- Uninstalling it removes what it stored.

## What it does not do

- **Group services and additional durations.** Services for groups are left out. If a service has several durations, only the first is given.
- **The whole of USP.** There is no USP profile file, so a client has to find the endpoint through the catalogue. Errors come as the text of a tool result and not as the error object that USP describes.
- **Keep a free time.** It can be gone when the customer calls or books.
- **Know what LatePoint does not know.** LatePoint says whether customers can cancel online, not whether they can by telephone. Every answer about services says so. A provider that has filled in a service area on level 0 is taken to visit its customers.

LatePoint's switch also opens LatePoint's own functions in the WordPress interface. Its function for free times then answers without a login as well. Its list of customers refused such a request in the test.

## Other booking plugins

Another plugin can be the source through the filter `commonhold_level_1_source`. It returns an array with two functions:

- `services()` returns a list of services with the keys that `latepoint_services()` in [`latepoint.php`](commonhold-level-1/latepoint.php) sets.
- `free( $service, $day )` returns the free times of one day, each with `day`, `minute` (of the day), `staff` and `location`.

The filter `commonhold_level_1_tools` adds tools to the endpoint. The plugin for [level 2](level-2.md) uses it.

## Tests

`php test-level-1.php` tests everything that does not need WordPress; the workflow runs it with PHP 7.4 and 8.3.

On 2026-12-30 the plugin was also run by hand in WordPress 7.2 with PHP 8.3, MariaDB 11, MCP Adapter 0.7.4 and LatePoint 5.7.13, with invented services, staff and one booking:

- The answers of all four tools matched the schemas of USP, and the Server Card matched its own.
- For three services and one week, the free times were the same as in LatePoint's booking form.
- The [check of level 1](../README.md#checking-level-1) found no errors and no warnings.
- The official MCP client for Python, version 1.30.0, asked for services and free times without a login. It used revision 2025-11-25.
- Claude Code answered questions about services and free times with it. [What came out](../README.md#first-results)

It has not been tried on a public website, with other AI assistants, with real bookings, or together with caching and security plugins.
