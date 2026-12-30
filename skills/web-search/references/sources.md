# Sources

Checked 2026-12-30 without API keys. Most rows come from one or two requests, so treat limits and access as likely, not guaranteed. Trust the script's current result over this file.

## Script sources

"Approval" means the query or URL goes to a third party and needs `--allow-external`.

| `--source` | Use for | Receives the request | Approval | Returns | Limit |
| --- | --- | --- | --- | --- | --- |
| `web` | General web | Exa, then You.com | Yes | Excerpts, dates when known | Exa: free quota, size unpublished. You.com: 100 calls a day |
| `community` | Posts on named sites, needs `--site` | You.com, one call per site | Yes | Excerpts, dates for about two thirds of posts | Shares the You.com quota |
| `discourse` | Forums that run Discourse, needs `--site` | The forum | No | Post excerpts with dates | Set by the forum |
| `github` | Repositories. Add `is:issue` or `is:pr` to search issues | GitHub | No | Descriptions, issue text | 10 searches a minute |
| `code` | Exact code strings in public repositories | grep.app | Yes | Code snippets with license | Unpublished |
| `stackoverflow` | Programming questions | Stack Exchange | No | Question text, score, accepted answer flag | 300 calls a day per address |
| `hackernews` | Technology discussion | Algolia, which runs the site's public search | No | Titles, points, comment counts | Unpublished |
| `arxiv` | Preprints | arXiv | No | Abstracts, dates | One request every 3 seconds |
| `crossref` | Published papers, DOIs | Crossref | No | Titles, authors, dates, some abstracts | Shared public pool |
| `wikipedia` | Background and terms, `--lang ko` for Korean | Wikimedia | No | Short excerpts | Keep requests sequential |
| `npm` | JavaScript packages | npm | No | Version, date, description | Unpublished |
| `mslearn` | Microsoft documentation | Microsoft | No | Document passages | Unpublished |
| `context7` | Library documentation. Start the query with the library name | Context7 | Yes | Documentation passages with source links | Unpublished |

`read` also takes `pypi:<name>` and `npm:<name>` for the current version and date. It reads GitHub issues, Stack Exchange questions, and Hacker News threads through their APIs, with answers or comments.

## Page readers

| `--via` | Strong at | Weak at |
| --- | --- | --- |
| `direct` (default) | Static pages, blogs, docs, most forums | Pages built by JavaScript, incomplete certificate chains |
| `you` | Script-heavy public pages, Korean law text | PDFs. Rate limited when calls overlap |
| `jina` | Converting pages and PDFs to Markdown | Slow sites time out. 20 requests a minute |
| `browser` | JavaScript pages, without sending the URL to a reader service | Machines behind a proxy, PDFs. Slower, about 3 to 20 seconds a page |

Example: the full text of a law on `law.go.kr` comes back as a menu through `direct`, and in full through `you`, `jina`, or `browser`.

## Communities

"Excerpt only" means the site refuses automated reading or forbids it. Use what the search returned and do not look for another way in.

| Community | Topics | Search | Read |
| --- | --- | --- | --- |
| clien.net | Phones, PCs, IT news | `community` | Post and comments |
| ruliweb.com | Games, hobbies | `community` | Post. Old links often gone |
| inven.co.kr | Online games | `community` | Post |
| bobaedream.co.kr | Cars | `community` | Post and comments |
| teamblind.com | Work, pay, companies | `community` | Post |
| theqoo.net | Entertainment, daily life | `community` | Post. Some comments missing |
| okky.kr | Korean developers | `community` | Post. Comments through `browser` |
| tistory.com, velog.io | Blogs, developer notes | `community` | Post |
| dcinside.com, ppomppu.co.kr, quasarzone.com | General, shopping, PC hardware | `community` | Excerpt only |
| fmkorea.com, reddit.com | General | `community` | Excerpt only |
| blog.naver.com | Reviews, local information | `community` | Excerpt only |
| cafe.naver.com | Hobby and local groups | Rarely found. Give a search link | No |
| Hacker News | Technology | `hackernews` | Full thread |
| Stack Overflow and Stack Exchange | Programming, specialist questions | `stackoverflow` | Question and answers |
| GitHub issues | Bugs and workarounds | `github` with `is:issue` | Issue and comments |
| Discourse forums | Products and projects | `discourse` | Post and replies, often as Markdown |

Search results mix old posts with new ones. Set `--since`, and check the date on each post. Results without a date stay in the list with a warning.

The table covers Korean and English communities because those were tested. For another language or country, pick communities this way:

1. Search the topic in that language with the local word for "review" or "forum", and note which discussion sites keep appearing.
2. Prefer sites whose posts show dates and replies over shops and link collections.
3. Pass them to `--site`. The script reports sites that refuse reading.

Social networks that need a sign-in are not covered.

## Why Google and Naver are links only

| Service | Reason |
| --- | --- |
| Naver search API | The [API terms](https://developers.naver.com/products/terms/) forbid entering results into AI (section 2.3) |
| Naver search pages | The terms of service forbid automated searching, and `robots.txt` blocks all robots |
| Naver Blog and Cafe pages | `robots.txt` states that bot access for AI training and retrieval-augmented generation is prohibited |
| Google search API | Custom Search JSON API is closed to new customers and ends on 2027-01-01 |
| Google search pages | The terms forbid automated access that breaks `robots.txt`, which blocks `/search` |

## Rules the script applies to a page

Before reading a page, the script checks that its address is public, then checks the site's `robots.txt`. It follows the rules for its own name (`web-search-skill`). Without such rules it follows the ones for `*` and the ones for `Claude-User`, `ChatGPT-User`, and `Perplexity-User`, the names sites use for pages an AI tool opens at a user's request. A page that any of them disallows, or a site that states `ai-input=no`, returns `BLOCKED`, whichever `--via` is used. Rules for training crawlers such as `GPTBot` do not apply.

On 2026-12-30 this closed several news sites, including nytimes.com, theguardian.com, bbc.com, theverge.com, yna.co.kr, and hani.co.kr. Use the search excerpt and give the link, or find another source.

If `robots.txt` cannot be fetched, the script reads the page and adds a warning. It does not apply `robots.txt` to documented public APIs, which have their own terms.

## Built-in tools

Built-in tools differ by agent and version. Check what is available before planning around it.

| Situation | What to do |
| --- | --- |
| No built-in search | Use the source's API or `--source web` after approval |
| Built-in search skips a site | In one test, Claude's search could not reach Reddit, while You.com returned excerpts |
| Built-in reader returns garbled Korean | The page uses EUC-KR. `read <URL>` decodes it |
| Built-in reader returns a summary | Read the page again with `read` before quoting it |

## Origin

The order of routes, the shared result format, and the split between errors that stop and errors that move on follow ideas from [Agent-Reach](https://github.com/Panniantong/Agent-Reach) (MIT, version 1.6.3). No code was copied.
