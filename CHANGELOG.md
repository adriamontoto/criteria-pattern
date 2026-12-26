# CHANGELOG

<!-- version list -->

## v5.0.1 (2026-12-26)

### 🐛 Bug Fixes

- Reject oversized numeric URL indexes with IntegrityError
  ([`426d978`](https://github.com/adriamontoto/criteria-pattern/commit/426d978eba247470e59038499a1a9aa474c2cf08))

### 📦 Build System

- Update dependencies to latest versions and clean up unused constraints
  ([`f02ffb2`](https://github.com/adriamontoto/criteria-pattern/commit/f02ffb2b61bb2226d5e8d83b1cc19525f99d4cc8))

- Update ty to 0.0.115 and rename its rules
  ([`f1f9d90`](https://github.com/adriamontoto/criteria-pattern/commit/f1f9d90c83af4a00bcc8ba4cd24a17f6b90f0c5e))

### 🤖 Continuous Integration

- Bump the actions-minor-patch group with 2 updates
  ([#189](https://github.com/adriamontoto/criteria-pattern/pull/189),
  [`1694aff`](https://github.com/adriamontoto/criteria-pattern/commit/1694aff4b910f0f5920dcee1c2eb7293661459e3))

- Bump the actions-minor-patch group with 2 updates
  ([#187](https://github.com/adriamontoto/criteria-pattern/pull/187),
  [`d265b62`](https://github.com/adriamontoto/criteria-pattern/commit/d265b6231b99c1e817ef70a1cbe4a99cb71a74be))

- Commits do not trigger a release by themselves
  ([`1f511e8`](https://github.com/adriamontoto/criteria-pattern/commit/1f511e8eb418d891b23290641483614952964a0f))

### 📚 Documentation

- Remove tests docstrings
  ([`2a595cf`](https://github.com/adriamontoto/criteria-pattern/commit/2a595cf99aa7d0c5fa3c7e16bfdf38ea12222606))

### 🚀 Performance Improvements

- Cache normalized default operator mapping per converter class
  ([`cb41ef7`](https://github.com/adriamontoto/criteria-pattern/commit/cb41ef73f8f3bace732bfb4dc3a544ed2284c9a3))

- Check IN list size before converting values
  ([`5220877`](https://github.com/adriamontoto/criteria-pattern/commit/52208778010b1532c1e5b6605d61ea1f356ba655))

- Construct filters and orders directly in BodyToCriteriaConverter
  ([`df1c9b1`](https://github.com/adriamontoto/criteria-pattern/commit/df1c9b10f1c86af1bd83be789b4be2d2fbaeb0fa))

- Read left pagination once in composed criteria
  ([`27aef02`](https://github.com/adriamontoto/criteria-pattern/commit/27aef02fc691b4049d291c77fd99f8ced241e0ce))

## v5.0.0 (2026-12-12)

### 🐛 Bug Fixes

- Make MySQL and MariaDB LIKE escaping valid for drivers and servers
  ([`33408a6`](https://github.com/adriamontoto/criteria-pattern/commit/33408a669c1cb65adaf7f581e982c0b0d1261cb6))

- Reject array overlap filters on JSON fields
  ([`f7c6108`](https://github.com/adriamontoto/criteria-pattern/commit/f7c610855002545453bbc398ccbfc4e8531a6e30))

- Restrict SQLite case-insensitive substring rendering and document overlap list limits
  ([`2b04ea3`](https://github.com/adriamontoto/criteria-pattern/commit/2b04ea3bd4b17461870849bafb2343a547976dd8))

### 📚 Documentation

- Document mixed operands, strict URL keys and SimpleURL ordering, ignore_case and references
  ([`26bf77b`](https://github.com/adriamontoto/criteria-pattern/commit/26bf77b15a42d76fba9e3286317d39f91e267db1))

- Sync SQL converter examples with generated output
  ([`76aba77`](https://github.com/adriamontoto/criteria-pattern/commit/76aba77e6c5b81276fe284422d122b40447daa2a))

### ✨ Features

- Implement per-field filter rules to request and SQL converters
  ([`a35a3e5`](https://github.com/adriamontoto/criteria-pattern/commit/a35a3e5b5c097fa3211e8305f799da009d9a988e))

- Mix literals and field references in UrlToCriteriaConverter and reject unknown filter keys
  ([`839b0b6`](https://github.com/adriamontoto/criteria-pattern/commit/839b0b6de20605fa612b36bfb441731da0743038))

- Support field references via value_field in UrlToCriteriaConverter
  ([`37da895`](https://github.com/adriamontoto/criteria-pattern/commit/37da8957d58eba19a89010d01e37151767096f7f))

- Support ignore_case_fields in BodyToCriteriaConverter
  ([`373e2be`](https://github.com/adriamontoto/criteria-pattern/commit/373e2be4a8e8f78ab3cbaee7f0bc96ef54208fe6))

- Support nested where expressions in UrlToCriteriaConverter
  ([`bbedf1e`](https://github.com/adriamontoto/criteria-pattern/commit/bbedf1ea61636e309eab4beeb2cd1090c06acecf))

- Support operator aliases and operator_mapping in UrlToCriteriaConverter
  ([`282ea65`](https://github.com/adriamontoto/criteria-pattern/commit/282ea65ca60c6c6dad2dadcd07bc6811145e25b1))

- Support ordering, ignore_case and field references in SimpleUrlToCriteriaConverter
  ([`749c078`](https://github.com/adriamontoto/criteria-pattern/commit/749c07812138162c4396c7d4001eb57e311fe38c))

### 🔨 Refactoring

- Share binary criteria logic between AndCriteria and OrCriteria
  ([`d685e9d`](https://github.com/adriamontoto/criteria-pattern/commit/d685e9dc6ad76079176d0fc90820f42beff03eea))

- Share converter validation helpers through internal base classes
  ([`9e8a587`](https://github.com/adriamontoto/criteria-pattern/commit/9e8a58730ca754163345d8e706e9a571be49f0c6))

### 🧪 Testing

- Align SQL converter test suites across dialects
  ([`806188b`](https://github.com/adriamontoto/criteria-pattern/commit/806188bfa5bdb14a361c0e8926d809ca918c2757))

- Implement unit test for filter error propagation in UrlToCriteriaConverter
  ([`49452da`](https://github.com/adriamontoto/criteria-pattern/commit/49452da6f5997b0e5187e1fa9278dfdaca8405af))

### Breaking Changes

- Order_by and ignore_case are now reserved parameter names instead of filter fields, and parameter
  names with malformed or non-numeric brackets raise IntegrityError.

## v4.6.0 (2026-12-07)

### ✨ Features

- Support case-insensitive URL filters
  ([`2873deb`](https://github.com/adriamontoto/criteria-pattern/commit/2873debbb922a8d5e5308b7e4d576ef74985a805))

## v4.5.1 (2026-12-07)

### 🐛 Bug Fixes

- Preserve encoded URL filter values
  ([`b21dcf5`](https://github.com/adriamontoto/criteria-pattern/commit/b21dcf59b793334f3e4d8bc1e44c92aeb3a90432))

- Support sorting by JSON fields in SQL converters
  ([`68b00f6`](https://github.com/adriamontoto/criteria-pattern/commit/68b00f62247ac004e7ca0542030179f21b6a8de8))

### 🤖 Continuous Integration

- Bump https://github.com/commitizen-tools/commitizen from v4.19.4 to 4.20.1
  ([#186](https://github.com/adriamontoto/criteria-pattern/pull/186),
  [`585b274`](https://github.com/adriamontoto/criteria-pattern/commit/585b2741f2d590d57f9d33c6c86473d6693e48f8))

- Bump the actions-minor-patch group with 7 updates
  ([#185](https://github.com/adriamontoto/criteria-pattern/pull/185),
  [`6555315`](https://github.com/adriamontoto/criteria-pattern/commit/65553153717bb60abe288fd1f808fc6408c0d717))

## v4.5.1 (2026-12-07)

### 🐛 Bug Fixes

- Support sorting by JSON fields in SQL converters
  ([`68b00f6`](https://github.com/adriamontoto/criteria-pattern/commit/68b00f62247ac004e7ca0542030179f21b6a8de8))

### 🤖 Continuous Integration

- Bump https://github.com/commitizen-tools/commitizen from v4.19.4 to 4.20.1
  ([#186](https://github.com/adriamontoto/criteria-pattern/pull/186),
  [`585b274`](https://github.com/adriamontoto/criteria-pattern/commit/585b2741f2d590d57f9d33c6c86473d6693e48f8))

- Bump the actions-minor-patch group with 7 updates
  ([#185](https://github.com/adriamontoto/criteria-pattern/pull/185),
  [`6555315`](https://github.com/adriamontoto/criteria-pattern/commit/65553153717bb60abe288fd1f808fc6408c0d717))

## v4.5.0 (2026-12-06)

### 🐛 Bug Fixes

- Align CodeQL action versions
  ([`90bbcb6`](https://github.com/adriamontoto/criteria-pattern/commit/90bbcb624f96e22fbf1b9c265c578d4467d3aa40))

### 📦 Build System

- Bump the uv-minor-patch group across 1 directory with 4 updates
  ([#177](https://github.com/adriamontoto/criteria-pattern/pull/177),
  [`1ef7c4f`](https://github.com/adriamontoto/criteria-pattern/commit/1ef7c4f74189a04fd2783c920dae181afa5c71dd))

- Bump urllib3 from 2.7.0 to 2.8.0
  ([#160](https://github.com/adriamontoto/criteria-pattern/pull/160),
  [`07c28a5`](https://github.com/adriamontoto/criteria-pattern/commit/07c28a5206a1da526fbeb1618cc97727544b9793))

### 🧹 Chores

- Update filelock package to version 4.3.2
  ([`1baf50c`](https://github.com/adriamontoto/criteria-pattern/commit/1baf50c5fc194e395be7bad7a8c8e5a243c6776d))

### 🤖 Continuous Integration

- Bump actions/checkout from 5.0.0 to 7.0.1
  ([#151](https://github.com/adriamontoto/criteria-pattern/pull/151),
  [`60727d1`](https://github.com/adriamontoto/criteria-pattern/commit/60727d1f68ef517723dda8aa8211b1d4e1ba78c7))

- Bump actions/download-artifact from 5.0.0 to 8.0.1
  ([#152](https://github.com/adriamontoto/criteria-pattern/pull/152),
  [`9597477`](https://github.com/adriamontoto/criteria-pattern/commit/959747773470410d042ef9ad21ae72e8fd5d94df))

- Bump actions/setup-python from 6.0.0 to 7.0.0
  ([#150](https://github.com/adriamontoto/criteria-pattern/pull/150),
  [`51fb71b`](https://github.com/adriamontoto/criteria-pattern/commit/51fb71bd1ed402e09a80e177c731c3ae4aa70d74))

- Bump github/codeql-action/analyze from 3.30.3 to 4.37.9
  ([#153](https://github.com/adriamontoto/criteria-pattern/pull/153),
  [`18e96ec`](https://github.com/adriamontoto/criteria-pattern/commit/18e96ec86c24ee2105137c938e96e9ad62673d68))

- Bump https://github.com/commitizen-tools/commitizen from v4.7.1 to 4.19.4
  ([#176](https://github.com/adriamontoto/criteria-pattern/pull/176),
  [`6fcc5cf`](https://github.com/adriamontoto/criteria-pattern/commit/6fcc5cfa3bba74338903b5877ad2398d9e6a233d))

- Bump the actions-minor-patch group across 1 directory with 7 updates
  ([#172](https://github.com/adriamontoto/criteria-pattern/pull/172),
  [`c449ae1`](https://github.com/adriamontoto/criteria-pattern/commit/c449ae169856db04e00223e6e69a87bc3eefa17f))

### ✨ Features

- Add overlap filters to criteria converters
  ([`a05f71d`](https://github.com/adriamontoto/criteria-pattern/commit/a05f71d7a04a7ccf1ae00b32bf7098626b149169))

- Support case-insensitive text matching
  ([`e15c926`](https://github.com/adriamontoto/criteria-pattern/commit/e15c926cc14f0a17d9706b65ae5123f284afbb77))

- Support field-to-field filter comparisons
  ([`e734c68`](https://github.com/adriamontoto/criteria-pattern/commit/e734c68f9077ab6fedda5df67253b467bb5a0943))

- Support filtering by mapped JSON fields
  ([`1d7c5da`](https://github.com/adriamontoto/criteria-pattern/commit/1d7c5da2d701d38623068a470a5fc2d4c372819a))

- Support nested JSON filters
  ([`3901bde`](https://github.com/adriamontoto/criteria-pattern/commit/3901bde708d4b988189d58fbe786149e9b278e4d))

### 🧪 Testing

- Update expectations for case-insensitive filters
  ([`a1dae24`](https://github.com/adriamontoto/criteria-pattern/commit/a1dae24a3b3d756cd0279b9e305058e885f84934))

## v4.4.0 (2026-11-07)

### ✨ Features

- Remove python-dateutil dependency
  ([`c0376de`](https://github.com/adriamontoto/criteria-pattern/commit/c0376dea1843ddc5d1b65a3c4a4e88e8e47e961a))

## v4.3.1 (2026-11-06)

### 🐛 Bug Fixes

- Declare typing-extensions for Python 3.11
  ([`6a80ea4`](https://github.com/adriamontoto/criteria-pattern/commit/6a80ea4144cd6b82b4e756484c5f7c7010b8e791))

## v4.3.0 (2026-11-06)

### ✨ Features

- Bump to python3.15
  ([`04ac5b8`](https://github.com/adriamontoto/criteria-pattern/commit/04ac5b803d0387cc1ad92922093275e66c8fa8a5))

## v4.2.0 (2026-10-29)

### 📦 Build System

- Harden uv execution
  ([`30004ec`](https://github.com/adriamontoto/criteria-pattern/commit/30004ec8452c8f4cccb845d1a8529468b01150ca))

### 🤖 Continuous Integration

- Bump actions/upload-artifact from 4.6.2 to 7.0.1
  ([#147](https://github.com/adriamontoto/criteria-pattern/pull/147),
  [`9931e1a`](https://github.com/adriamontoto/criteria-pattern/commit/9931e1aa6bfcb6dd8026fd76006d8ab89b0f51d3))

- Bump astral-sh/setup-uv from 7.3.1 to 10.0.1
  ([#148](https://github.com/adriamontoto/criteria-pattern/pull/148),
  [`dbb07b0`](https://github.com/adriamontoto/criteria-pattern/commit/dbb07b087e3090f9d5cf2fcdb243eee983ec69ab))

- Bump github/codeql-action/init from 3.30.3 to 4.37.9
  ([#145](https://github.com/adriamontoto/criteria-pattern/pull/145),
  [`94bab88`](https://github.com/adriamontoto/criteria-pattern/commit/94bab8879787df7850d5e288a0234a7a5dbe2aea))

- Bump py-cov-action/python-coverage-comment-action from 3.39 to 4.3
  ([#146](https://github.com/adriamontoto/criteria-pattern/pull/146),
  [`39cfeb0`](https://github.com/adriamontoto/criteria-pattern/commit/39cfeb019c1c99c978dd3a0e4275178f41dabeda))

- Bump the actions-minor-patch group with 4 updates
  ([#144](https://github.com/adriamontoto/criteria-pattern/pull/144),
  [`eb13056`](https://github.com/adriamontoto/criteria-pattern/commit/eb130560ff9ef08a09601412252b9a42883c8765))

- Update those commit types that create a new version
  ([`93f7d20`](https://github.com/adriamontoto/criteria-pattern/commit/93f7d2004e84b3d4d5b7ab06bec169d9ebc5e40c))

### 📚 Documentation

- **ci**: Correct generated changelog release spacing
  ([`0017e5f`](https://github.com/adriamontoto/criteria-pattern/commit/0017e5faa3f18d5c91e148a12e8e1e3140d4352a))

### ✨ Features

- Implement criteria.clean_orders method
  ([`d902d17`](https://github.com/adriamontoto/criteria-pattern/commit/d902d1727285a865b8c19b495c21455470df96cb))

## v4.1.1 (2026-09-04)

### 📦 Build System

- Use ty instead of mypy
  ([`63ea2d5`](https://github.com/adriamontoto/criteria-pattern/commit/63ea2d5c55b2beeebe7ece5ec3a46e6c96441528))


## v4.1.0 (2026-06-17)

### ✨ Features

- Implement criteria-pattern skill for AI agents
  ([`e317700`](https://github.com/adriamontoto/criteria-pattern/commit/e317700408894bf91c5d8f20fe2f0591174473a6))

## v4.0.0 (2026-06-01)

### 🐛 Bug Fixes

- Deny all fields when valid_* allowlists are omitted or empty
  ([`47cb308`](https://github.com/adriamontoto/criteria-pattern/commit/47cb308da817631c2aad8074dc80bdb4fe821e28))

- **converters**: Quote MySQL and MariaDB SQL identifiers with backticks
  ([`8b0d188`](https://github.com/adriamontoto/criteria-pattern/commit/8b0d188e086a37dd2e42a216b7fd365ae35e1755))

- **converters**: Validate criteria against mapped SQL column names
  ([`a5f6aa8`](https://github.com/adriamontoto/criteria-pattern/commit/a5f6aa8316cfca11f6e3506219baee7427fa2421))

### ✨ Features

- Ensure check_*_injection to true by default
  ([`6f2dd5c`](https://github.com/adriamontoto/criteria-pattern/commit/6f2dd5ca89f824da75dd4387ddd5119c792c2776))

- **converters**: Enhance criteria converters with valid_* allowlists
  ([`6ee2ccf`](https://github.com/adriamontoto/criteria-pattern/commit/6ee2ccfc9477109463232581ba6b7b3a288bf803))

- **converters**: Implement structural bounds and LIKE wildcard escaping
  ([`531255c`](https://github.com/adriamontoto/criteria-pattern/commit/531255c71780d2799135674e5dfc32766a1fde92))

## v3.11.0 (2026-05-18)

### ✨ Features

- Implement BodyToCriteriaConverter to parse criteria from request bodies
  ([`e5955ad`](https://github.com/adriamontoto/criteria-pattern/commit/e5955ada45f88656bc2c3233a80deec251505159))

## v3.10.0 (2026-05-18)

### ✨ Features

- Implement SimpleUrlToCriteriaConverter to parse URL query strings into Criteria objects
  ([`088e5e5`](https://github.com/adriamontoto/criteria-pattern/commit/088e5e5117a913342c43152c012f8c10e45eaf22))

## v3.9.0 (2026-05-18)

### 📦 Build System

- Use sqlglot[c] because sqlglot[rs] is deprecated
  ([`3eb0c50`](https://github.com/adriamontoto/criteria-pattern/commit/3eb0c501e18e4d52190d62959720ce658b3abf3c))

### ✨ Features

- Introduce AGENTS.md
  ([`de74d7b`](https://github.com/adriamontoto/criteria-pattern/commit/de74d7b955c80f6096423c5237df6ea5f1011681))

## v3.8.0 (2025-12-10)

### ✨ Features

- Support python 3.14
  ([`88e18ae`](https://github.com/adriamontoto/criteria-pattern/commit/88e18aee4e3cdfd6bb0d9c149da4617a9ed89351))

## v3.7.0 (2025-09-22)

### ✨ Features

- Implement clean_pagination method to Criteria and its subclasses to clear pagination attributes
  ([`ac03c6e`](https://github.com/adriamontoto/criteria-pattern/commit/ac03c6e9e4879616635b47e10363719ac6807f53))

## v3.6.1 (2025-09-18)

### 🐛 Bug Fixes

- Update query parameter names from 'pageNumber' and 'pageSize' to 'page_number' and 'page_size'
  ([`8e33c0d`](https://github.com/adriamontoto/criteria-pattern/commit/8e33c0d1bb58437c1f2727e96d8a73173d4ef7ee))

## v3.6.0 (2025-09-16)

### ✨ Features

- Replace TypeError and ValueError to IntegrityError
  ([`3591109`](https://github.com/adriamontoto/criteria-pattern/commit/3591109ebfc4ef07e6c38502d6211dc1bdd871ea))

## v3.5.1 (2025-09-16)

### 🐛 Bug Fixes

- Update query parameter names from 'page_number' and 'page_size' to 'pageNumber' and 'pageSize'
  ([`535d4ca`](https://github.com/adriamontoto/criteria-pattern/commit/535d4cafa3066806ea2b0eb3804e59222622f922))

## v3.5.0 (2025-09-16)

### ✨ Features

- Implement IntegrityError
  ([`cc90a9d`](https://github.com/adriamontoto/criteria-pattern/commit/cc90a9dea8b981bbd9790420d9ba1e0cd8e463bd))

## v3.4.0 (2025-09-16)

### ✨ Features

- Implement pagination bounds validation to criteria converters and URL converter
  ([`e223adf`](https://github.com/adriamontoto/criteria-pattern/commit/e223adf7c92d4e12863fef2e3dd399c7b10e0881))

## v3.3.0 (2025-09-16)

### ✨ Features

- Move pagination parameters to query placeholders
  ([`1c4a8a8`](https://github.com/adriamontoto/criteria-pattern/commit/1c4a8a8c0631432ddfd6e64d60ac4c0aa2fa4483))

## v3.2.0 (2025-09-15)

### ✨ Features

- Implement directions validation to converters
  ([`d015d33`](https://github.com/adriamontoto/criteria-pattern/commit/d015d333b5190f52a0d8f46cb20bfc155169fcbf))

## v3.1.0 (2025-09-15)

### ✨ Features

- Implement operator validation to converters
  ([`7afa9c1`](https://github.com/adriamontoto/criteria-pattern/commit/7afa9c1ed694508019eddf1680945662888f2ad8))

## v3.0.3 (2025-09-15)

### 🐛 Bug Fixes

- Solve filtering issue when single filter
  ([`4125e29`](https://github.com/adriamontoto/criteria-pattern/commit/4125e29065a7d9e5558ba1f44f4d1de9adf0846d))

## v3.0.2 (2025-09-15)

### 🐛 Bug Fixes

- Return pagination size and number in combined criteria
  ([`241a09c`](https://github.com/adriamontoto/criteria-pattern/commit/241a09cf32110ec6ae03e41fb196a0f985d10b95))

## v3.0.1 (2025-09-15)

### 🐛 Bug Fixes

- Solve a bug while using multiple filters in the same criteria
  ([`3051d00`](https://github.com/adriamontoto/criteria-pattern/commit/3051d0026edd9de9d5b28eccc304f0383bd9a2a4))

## v3.0.0 (2025-09-15)

### ✨ Features

- Rename converter folder to converters
  ([`0524679`](https://github.com/adriamontoto/criteria-pattern/commit/052467950b46a569ca793c2a792c26e3014e31ec))

## v2.2.0 (2025-09-11)

### 📦 Build System

- Using sqlglot[rs] for faster runtime
  ([`0a4bbe4`](https://github.com/adriamontoto/criteria-pattern/commit/0a4bbe41df5325d028bacf4de647f3351503a720))

### ✨ Features

- Implement url to criteria converter and its tests
  ([`c5b5b37`](https://github.com/adriamontoto/criteria-pattern/commit/c5b5b37282e679f65e3bec4b7496229160818c20))

## v2.1.1 (2025-09-10)

### 🐛 Bug Fixes

- Enhance CriteriaToPostgresqlConverter to quote identifiers
  ([`3038593`](https://github.com/adriamontoto/criteria-pattern/commit/30385936c03d0088cad9d69af3bdb3da7a5878c3))

- Enhance CriteriaToSqliteConverter to quote identifiers
  ([`966a35e`](https://github.com/adriamontoto/criteria-pattern/commit/966a35e79e1a6f5cd72ad5c1edd317d0f15d134d))

- Enhance MySQL and Mariadb converters to use their dialect parameter style
  ([`1af2496`](https://github.com/adriamontoto/criteria-pattern/commit/1af24968ea3c1bc063ab0a238fe5e26cf06322c1))

- Enhance MySQL and Mariadb converters to use their dialect parameter style
  ([`4ae0446`](https://github.com/adriamontoto/criteria-pattern/commit/4ae0446f998cd284d58ffbda2c6c5a91b25ff3ce))

## v2.1.0 (2025-09-10)

### 🐛 Bug Fixes

- Update FilterOperatorMother to exclude specific operators that can cause random test failures
  ([`eafad7d`](https://github.com/adriamontoto/criteria-pattern/commit/eafad7dfa9dcf555a6cca3206d7f385ca186a7b4))

### ✨ Features

- Implement sqlite criteria converter
  ([`b05576b`](https://github.com/adriamontoto/criteria-pattern/commit/b05576be4742f4819040471e658e0cc01e09a0c1))

## v2.0.0 (2025-09-10)

### ✨ Features

- Change raw sql converter name to postgresql
  ([`83ce2b1`](https://github.com/adriamontoto/criteria-pattern/commit/83ce2b14fe88606dd7313721ae05dc93e65dbae3))

- Implement criteria to mysql and mariadb converters
  ([`73a67ff`](https://github.com/adriamontoto/criteria-pattern/commit/73a67ff369812370e2f3ab9e03f36309aef816e9))

## v1.3.0 (2025-09-10)

### 🐛 Bug Fixes

- Remove redundant colons in error messages for InvalidColumnError and InvalidTableError
  ([`631bfcc`](https://github.com/adriamontoto/criteria-pattern/commit/631bfcce1d355ed64b657a98e18cd2dc36def147))

### ✨ Features

- Implement criteria pagination
  ([`0b89c05`](https://github.com/adriamontoto/criteria-pattern/commit/0b89c057ce10b3348134f03975ff2d9cff4bc008))

## v1.2.0 (2025-09-09)

### ✨ Features

- Enhance model constructors with title and parameter attributes
  ([`65b1b77`](https://github.com/adriamontoto/criteria-pattern/commit/65b1b77f5f483d0292f73406ded5f5caebc8d24a))

## v1.1.0 (2025-09-07)

### ✨ Features

- Implement in and not in operators
  ([`e5294ee`](https://github.com/adriamontoto/criteria-pattern/commit/e5294eeffb77be81cae131b7f9dd36714279f92d))

## v1.0.0 (2025-07-20)

### ✨ Features

- Implement hole library using value objects pattern library
  ([`7427554`](https://github.com/adriamontoto/criteria-pattern/commit/7427554202bfbc6b9c08dd4b1cee209e8bc8cc9a))

## v0.1.1 (2025-06-15)

### 📦 Build System

- Update package license locations
  ([`4c05682`](https://github.com/adriamontoto/criteria-pattern/commit/4c05682394b245e8d4f3df23e2c3c3952a76066f))

## v0.1.0 (2025-06-15)

### 🐛 Bug Fixes

- --requirements parameter was not working in requirements file
  ([`5842d22`](https://github.com/adriamontoto/criteria-pattern/commit/5842d22089fbc9a7dc687a44bf27aa5614cde73d))

- Add @override decorator to AndCriteria.orders method
  ([`2d6f519`](https://github.com/adriamontoto/criteria-pattern/commit/2d6f51955c67a5f8b6a24896714e35e84a48ed66))

- Add test to make file folders
  ([`1a7e752`](https://github.com/adriamontoto/criteria-pattern/commit/1a7e7528aa3d6a8b2b181274644cf0f5792dd964))

- Add unique decorator to filter operator enum
  ([`9dce440`](https://github.com/adriamontoto/criteria-pattern/commit/9dce4402798d08b5cd50f65831e932e713bf1e01))

- Add unique decorator to filter operator enum
  ([`cff3973`](https://github.com/adriamontoto/criteria-pattern/commit/cff39738030c4ebd4c33917db31ae62504cf72b3))

- Allow or, and criteria to access criteria method filters and orders
  ([`03b5f56`](https://github.com/adriamontoto/criteria-pattern/commit/03b5f568b493aebdfe6f3c83519982f361c31022))

- Change PyPI URL to point to criteria-pattern in publish workflow
  ([`860485b`](https://github.com/adriamontoto/criteria-pattern/commit/860485b9b5f720d51085baed3b4cfa337a703e54))

- Dict.get can not have default argument
  ([`59e21be`](https://github.com/adriamontoto/criteria-pattern/commit/59e21bef169b12b229ca34602be61c00e130fb7f))

- Fix a typo
  ([`d78e8d4`](https://github.com/adriamontoto/criteria-pattern/commit/d78e8d443b2555ba7c3dedbd621e852c96c2309b))

- Fix a typo of functions names
  ([`64338f9`](https://github.com/adriamontoto/criteria-pattern/commit/64338f93f54aaba3a309c06a9efda1fdb1f779c7))

- Move NOT operator outside the parentheses
  ([`8ae7ed2`](https://github.com/adriamontoto/criteria-pattern/commit/8ae7ed22ca430fd5cf1a5164d15fb8320e623b41))

- Remove generic type on criteria classes
  ([`c462c99`](https://github.com/adriamontoto/criteria-pattern/commit/c462c9994623ee4e17a615e80436bfe54c73d8ab))

- Remove SqlAlchemyConverter from the converter module's exports to prevent installing sqlalchemy if
  not used
  ([`50da2b8`](https://github.com/adriamontoto/criteria-pattern/commit/50da2b83fed7461becd1d410b6d753bd3490b511))

### 📦 Build System

- Accept all packages versions that not exceed the major
  ([`bb1748d`](https://github.com/adriamontoto/criteria-pattern/commit/bb1748d1af809443f9af7ca2e9b140fae74c12b5))

- Add faker as dev requirements
  ([`db40f95`](https://github.com/adriamontoto/criteria-pattern/commit/db40f95b78d8fb805fd6d92a35498c20a7a2100d))

- Add sqlalchemy as project dependency
  ([`b551c8c`](https://github.com/adriamontoto/criteria-pattern/commit/b551c8cf5ef3ddc27e2d804a537dd6ccd41c366b))

- Add sqlglot as package development dependency
  ([`df57dc4`](https://github.com/adriamontoto/criteria-pattern/commit/df57dc40d09f7a227cd36f8b7dc257396193cba9))

- Change package versioning to date based
  ([`9a7f959`](https://github.com/adriamontoto/criteria-pattern/commit/9a7f95944e333affcc14656ed2f7c62d87f5376b))

- Prepare version 2024.11.05
  ([`f485318`](https://github.com/adriamontoto/criteria-pattern/commit/f485318de922835c980963e5e0efe4d14f2b7385))

- Remove requirements files
  ([`e9312dd`](https://github.com/adriamontoto/criteria-pattern/commit/e9312dd16ed183ce9823bcc1c7ff0af17cef8140))

- Update dependencies in pyproject.toml
  ([`811047a`](https://github.com/adriamontoto/criteria-pattern/commit/811047a3dc1d86b4cdd0cadc3779612dc5be5d81))

- Update dev dependencies to use version ranges for better compatibility and future-proofing
  ([`ad2eee0`](https://github.com/adriamontoto/criteria-pattern/commit/ad2eee09ddddb587a042a14b3d9c827e5198d1d5))

- Update faker requirement
  ([`49e22d9`](https://github.com/adriamontoto/criteria-pattern/commit/49e22d9af0a796130282879054d60cddcc69d4ed))

- Update faker requirement
  ([`0cfd083`](https://github.com/adriamontoto/criteria-pattern/commit/0cfd08317be72a769bf4c14e0a03c3eb6203f41d))

- Update faker requirement
  ([`dc2d42a`](https://github.com/adriamontoto/criteria-pattern/commit/dc2d42ae2bb61bd3b13abfe01299ae08b81947f4))

- Update faker requirement
  ([`433dcf1`](https://github.com/adriamontoto/criteria-pattern/commit/433dcf1528feb48536f813ababf66a17a4fc8852))

### ✨ Features

- Adapt code to run in python 3.11
  ([`9ccbb5c`](https://github.com/adriamontoto/criteria-pattern/commit/9ccbb5cd8b63b57d658659807cbced6e261c4767))

- Add __all__ attribute to import all criteria objects
  ([`f53ff65`](https://github.com/adriamontoto/criteria-pattern/commit/f53ff651c98e3462539cb7d376532fcfa6e2b752))

- Add a basic implementation of criteria to sqlalchemy query
  ([`b0e34d1`](https://github.com/adriamontoto/criteria-pattern/commit/b0e34d1ab829027c750f528d134e55cc6088cbc4))

- Add column_mapping parameter so frontend names can be mapped in the backend models or tables
  ([`9376727`](https://github.com/adriamontoto/criteria-pattern/commit/9376727935fb0f966409c9f0c8e6518dd8be106e))

- Add issues template
  ([`2c7b643`](https://github.com/adriamontoto/criteria-pattern/commit/2c7b64318964d7ba5172866791ee7ebc2780b316))

- Add not like operator
  ([`d59fcc7`](https://github.com/adriamontoto/criteria-pattern/commit/d59fcc701ec930e62b0d198029897683c92f5b58))

- Add py.typed file to the package
  ([`8b457fe`](https://github.com/adriamontoto/criteria-pattern/commit/8b457fe0b2bc02d6e066621a32da0880527a33bd))

- Add test folder
  ([`4e23381`](https://github.com/adriamontoto/criteria-pattern/commit/4e23381ba165cbcb797a1f901307415fbcbd4c63))

- Allow and and or operators to use left and right orders
  ([`72bd50b`](https://github.com/adriamontoto/criteria-pattern/commit/72bd50b00e5d2fec97f0d9a701fc74536fb71e2d))

- Bump version to 2024.09.24 in __init__.py for release planning
  ([`bd4ba01`](https://github.com/adriamontoto/criteria-pattern/commit/bd4ba0173b16eac3f16714f3a8e70414d5e78735))

- Create test criteria mother
  ([`97090d4`](https://github.com/adriamontoto/criteria-pattern/commit/97090d48e2d6993e8cf849c1e80957dae1f258c5))

- Create test filter mother
  ([`49ea20c`](https://github.com/adriamontoto/criteria-pattern/commit/49ea20c49ce47e9716c667ae74ff30d6075a0bf1))

- Create test order mother
  ([`6ab3307`](https://github.com/adriamontoto/criteria-pattern/commit/6ab3307b99bec21e655c9720badf624ea8e9ebb4))

- Extend license year range to 2024-2025
  ([`358f01d`](https://github.com/adriamontoto/criteria-pattern/commit/358f01d5b7e15985a75146248e80e4e7e6bd0051))

- Implement all filter operators
  ([`5cead6b`](https://github.com/adriamontoto/criteria-pattern/commit/5cead6be16727864c5c9555478e1cef7f52ed42c))

- Implement and logic with a new class AndCriteria
  ([`8d2720a`](https://github.com/adriamontoto/criteria-pattern/commit/8d2720af513fdc04223fc02fe4278880df6df903))

- Implement and operator to criteria class
  ([`217e6a6`](https://github.com/adriamontoto/criteria-pattern/commit/217e6a69b7c0a5681d734c0f8ba680b4e7173d87))

- Implement column mapping to change the filter name to the database filed
  ([`f0de9ad`](https://github.com/adriamontoto/criteria-pattern/commit/f0de9ad1c00b72394eb82792479eaf770b37e733))

- Implement columns injection prevention
  ([`a88b54c`](https://github.com/adriamontoto/criteria-pattern/commit/a88b54c90bdebe4da025e94d313f7a8379bb6cd5))

- Implement converter interface
  ([`c8a33ca`](https://github.com/adriamontoto/criteria-pattern/commit/c8a33cab614a234e9be082950bd7364f8531c4f5))

- Implement criteria field injection prevention
  ([`d89b693`](https://github.com/adriamontoto/criteria-pattern/commit/d89b6937e4196dda9750f94e1f739ef74066bb60))

- Implement criteria pattern class
  ([`9a9c5e0`](https://github.com/adriamontoto/criteria-pattern/commit/9a9c5e0b2a6b5b8d541c813c28703fb446f402d5))

- Implement criteria to raw sql queries
  ([`b32c6d4`](https://github.com/adriamontoto/criteria-pattern/commit/b32c6d470286c0816bec54d4122e71452aabe758))

- Implement filter and filter operator
  ([`e9c77ed`](https://github.com/adriamontoto/criteria-pattern/commit/e9c77eda96fc73346b801d58dc6c1afa4997f4f2))

- Implement not criteria logic
  ([`3743da3`](https://github.com/adriamontoto/criteria-pattern/commit/3743da3232fc804f66e2390826f92905a5763305))

- Implement or logic with OrCriteria class
  ([`8f8eef7`](https://github.com/adriamontoto/criteria-pattern/commit/8f8eef70bc3d53e35d1318e631a20e73716866af))

- Implement order to criteria
  ([`6ba9c63`](https://github.com/adriamontoto/criteria-pattern/commit/6ba9c63487ff45a8bc5a8fcc526f16ed907d568e))

- Implement table injection prevention
  ([`6afa1fc`](https://github.com/adriamontoto/criteria-pattern/commit/6afa1fcd381fc4995d0cc3ff3d09633609ced4c7))

- Improve Filter and Order string representations
  ([`2f19cde`](https://github.com/adriamontoto/criteria-pattern/commit/2f19cde9a26608ef5384d7a9f4c1c952c00e83dc))

- Improve sqlalchemy converter type hints
  ([`a818c7c`](https://github.com/adriamontoto/criteria-pattern/commit/a818c7c6800bf3937922c10b0fe405f5a97c6694))

- Prevent sql injection in sql converter where clauses
  ([`7288844`](https://github.com/adriamontoto/criteria-pattern/commit/7288844e57435c8fcc423b685cdfe51eacf59c92))

- Remove converter interface
  ([`bbcb5ef`](https://github.com/adriamontoto/criteria-pattern/commit/bbcb5efc4dd7f9ad830c8a1b432e5e49dacfc73e))

- Remove sqlalchemy support
  ([`43827dc`](https://github.com/adriamontoto/criteria-pattern/commit/43827dc24319ace2e4b6d848b1bafc2b1783fa19))

- Remove support of IN operator
  ([`a8aa308`](https://github.com/adriamontoto/criteria-pattern/commit/a8aa308497601880e77c2e3661929edc3a371584))

- Repository configuration
  ([`a4b344a`](https://github.com/adriamontoto/criteria-pattern/commit/a4b344a2ff1333296f5b7d95f496eb96b414bebc))

- Support select all columns with *
  ([`302f834`](https://github.com/adriamontoto/criteria-pattern/commit/302f83473dde205c02e1fbc47fcdc10fd6025dcb))
