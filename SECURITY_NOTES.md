# SECURITY_NOTES

Story text with HTML like `<b>test</b>` must be handled safely when shown on a page (XSS). Revisit at N7.

## Things to handle (from my plan)

| Risk                               | Where it can show up                                        | When                                                                  |
| ---------------------------------- | ----------------------------------------------------------- | --------------------------------------------------------------------- |
| XSS (HTML or script in text)       | Story, product name, anything a user types, shown on a page | Test early in N3, full pass at N7                                     |
| SQL injection                      | Search box, pincode, login                                  | N4 and N5, full pass at N7                                            |
| IDOR (seeing another user's order) | Order history, order tracking                               | N5 and N6, full pass at N7                                            |
| Weak passwords storage             | Registration and login                                      | N5 (hash passwords)                                                   |
| Bad input                          | Pincode must be exactly 6 digits, quantities, empty fields  | N5 and N8                                                             |
| Secrets in Git                     | `.env`, tokens, the internal-call secret                    | Always. The internal secret is separate from the webhook secret (I3). |
| Private files in Git               | Screenshots                                                 | Folder `screenshots/` is ignored                                      |

## Rule

Each item gets a written test (attack case) before I call it done, and the result goes in a THREAT_MODEL.md at N7.
