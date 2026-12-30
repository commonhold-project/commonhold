# Level 0 for WordPress

A plugin for level 0 of the [small-provider profile](../profile.md#level-0). The provider fills in one form, and the plugin publishes the description and the catalogue. The profile is an outline, so the form can change.

It is a version for trying out. It is not in the WordPress plugin directory.

A second plugin lets agents ask for free appointments: [level 1 for WordPress](level-1.md). A third one, only for test websites, lets them book: [level 2 for WordPress](level-2.md).

## Use

1. Copy the folder [`commonhold-level-0`](commonhold-level-0/) to `wp-content/plugins/`, or upload it as a zip file, and activate the plugin.
2. Fill in **Settings → Business description**. The page says what is still missing.
3. Tick **Publish the description**.
4. Check the result with [`check.py`](../README.md#checking-them).

The plugin then answers at `/.well-known/ai-catalog.json` and `/business.jsonld`, and the head of the home page leads to the catalogue. Without permalinks the web server does not pass these paths to WordPress; the two addresses then have a query instead, and only the element in the head leads to them.

The shortcode `[commonhold_business]` shows the same data on a page. That way the website and the files cannot say different things.

## What it does

- It publishes only when all [required fields](../profile.md#the-description) are there and the provider has ticked the box.
- It does not ask for the street, because it can be a private home, and does not fill in the administrator's email address.
- It makes no calls to other servers and writes no files. Uninstalling it removes what it stored.
- `updatedAt` changes only when the description or the entry does.
- Other plugins can add entries with the filter `commonhold_level_0_catalogue`.

## What it does not do

- **Sign the catalogue.**
- **Read an existing website or the products of a shop.** For the first there is [`generate.py`](../README.md#writing-the-files).
- **Notice a page that says something else.** `check.py` does.
- **Replace a real file.** If one exists at one of the addresses, the web server answers with it.
- **Work in every setup.** Some web servers refuse paths that start with a dot. If WordPress runs in a subfolder, the catalogue is in that subfolder too, and only the element in the head leads to it.

The form is in English and can be translated. It contains no translation yet.

## Tests

`php test.php` tests everything that does not need WordPress; the workflow runs it with PHP 7.4 and 8.3 and then runs `check.py` on the result. On 2026-12-30 the plugin was also run by hand in WordPress 7.2 and 6.5 with PHP 8.3 and an SQLite database: filling in the form, publishing, changing, access without a login, and `check.py` on the published files. It has not been tried with MySQL, on a public website or together with caching and security plugins.
