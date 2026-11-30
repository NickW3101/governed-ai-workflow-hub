
# Credential-safe webhook

> **Evidence tier:** the production helper (42 lines, standard library) ran November 15 through November 26, 2026, and depended on a host platform's credential-injection helper that doesn't exist outside it. `hub/webhook.py` is a **portable rebuild of the same design** (November 27, 2026) that runs anywhere and is covered by tests against a local server.

## Why it exists
The writer needs to wake the checker the moment a board entry lands, without polling and without a credential ever touching a file, an argument or a log.

## Design rules
| Rule | Reason |
|---|---|
| Secret fetched at call time from a provider (an environment variable by default) | never in the file, the arguments or the shell history |
| Host allow-list checked **before** the secret is read | a typo'd or hostile URL never sees the credential |
| Redirects refused | a redirect is how a scoped credential ends up on a host it was never meant for |
| HTTPS only (plain HTTP to localhost for tests) | no credential in clear text |
| Error messages and logs pass through redaction | the secret can't leak through an exception string |
| A 401 returns a hint about the `Bearer ` prefix | the most common real failure, fixed by re-entering the value, never by editing code |
| Retry once immediately, then run the fallback (for example, email) in the same run | a missed wake-up costs hours; asking first costs more |
| The ping carries only a pointer | substance lives on the board, where it is versioned and checked |
| No social, test or unrequested pings | every ping is either a real board entry or an explicit request |

