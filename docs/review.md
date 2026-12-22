# Reviewing the landscape

The [standards landscape](landscape.md) was compiled from desk research. The author's side has checked every entry against its primary source again, as stage 1 of the [roadmap](roadmap.md) requires. What is missing is a check by someone else. No stage waits for it, but it is the only independent confirmation the map can get. This page says what such a check involves and how to report it.

Nobody is asked to review the whole page. One section, or the one entry you know best, is useful.

## What to check

For each entry:

1. **Status.** Is the version or maturity level the latest one, and is its date right?
2. **Governance.** Are the body that owns the specification and its licence named correctly?
3. **Purpose.** Does the entry describe what the specification does, in terms its authors would accept?
4. **Reported adoption.** Is each figure attributed and dated, and marked with † where it comes from a vendor or from a party with a commercial interest?
5. **Source.** Does the link lead to the primary source, and does that source support the entry?

For a section as a whole: is a specification missing that belongs there?

In the table of standards bodies, the column "What it leaves out" matters most, because several entries in the [gap register](gaps.md) rest on it. Please check each exclusion against the charter or scope statement itself.

## How to report

A confirmation is as useful as a correction. "I read these five entries against their sources on 2026-12-10 and they are correct" moves the project forward.

- **To report a review**, open an issue with the [*Landscape review* form](https://github.com/commonhold-project/commonhold/issues/new?template=landscape-review.yml). It asks which entries you checked, on which date, and what you found. A review is recorded only when it was reported this way, so that every line of the record links to a public report. A review sent by email or in a chat is not recorded; please put it into the form. The form needs a GitHub account.
- **To correct a single entry**, use the *Landscape correction or addition* form, or open a pull request.
- **If a listed gap is already being closed somewhere**, use the *Gap report* form.

A correction needs a link to the primary source and the date you read it. The rules for factual content are in [CONTRIBUTING.md](../CONTRIBUTING.md#rules-for-factual-content).

## Affiliation

People who work on a specification know it best, and their review is welcome. If you work on a specification you checked, or for an organisation that backs it, please say so in the report. The connection is recorded together with the review.

## Reviewing with an AI model

A review may be done with the help of an AI model, and it counts. Two conditions apply. The model reads the primary sources for the check and does not answer from memory. The person who reports the review has looked at the result and stands behind it. Please say in the report that a model helped.

The landscape was itself compiled with the help of a model. What you know from your own work is the part a model cannot add, so a remark such as "this is out of date, the group decided otherwise last month" is worth more than a confirmed version number.

## What a review means

A review confirms or corrects statements of fact. It does not endorse this project, its architecture or its conclusions, and it will not be presented as an endorsement. Reviewers are named in the record below only if they agree to it.

## Review record

An entry counts as reviewed when someone other than the person who wrote or last changed it has read it against its primary source. The maintainer adds a line here for each review reported through the form, with a link to the report.

| Date | Section | Entries | Reviewed by | Affiliation | Result | Report |
|---|---|---|---|---|---|---|

No review has been recorded yet.

## Checks by the author's side

These are not reviews, and they do not make an entry count as reviewed. They are listed because the exit criterion of stage 1 rests on them.

| Date | Scope | Done by | Result | Could not be read |
|---|---|---|---|---|
| 2026-12-22 | Every entry of the landscape and of the gap register, 103 at the time | Claude, an AI model by Anthropic, the company that created MCP and Agent Skills, on behalf of the maintainer | 40 entries without a finding, 63 with at least one; corrected in [#24](https://github.com/commonhold-project/commonhold/pull/24), [#25](https://github.com/commonhold-project/commonhold/pull/25), [#26](https://github.com/commonhold-project/commonhold/pull/26), [#27](https://github.com/commonhold-project/commonhold/pull/27), [#28](https://github.com/commonhold-project/commonhold/pull/28) and [#29](https://github.com/commonhold-project/commonhold/pull/29). Seven rows added on the way were checked the same day; two of them are corrected in [#31](https://github.com/commonhold-project/commonhold/pull/31) | The texts of ITU-T F.748.93, of EMVCo's draft framework and of the member drafts at the FIDO Alliance |
