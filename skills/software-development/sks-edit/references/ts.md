# TypeScript Authoring

TypeScript written and reviewed to the org strictness bar: unknown data is
parsed into typed values once at the code's edge, types flow from schemas,
functions are small and read top to bottom, and nothing is cast or smuggled
through `unknown`.

This file carries the scope detail, loaded on demand: strictness and
type-design rules, error-handling rules, NestJS modules and guards,
vitest with `mockDeep`/faker, zod schemas and env config, and the
cloud-pi-native/console repository sections below.

## When to Use

- Writing new TypeScript in an org repo: modules, services, specs, shared
  packages.
- Reviewing a TypeScript diff — `sks-review` applies these as findings.
- Realigning an old branch to current conventions: grep the shared packages
  for an existing type or schema before declaring a new one; a local
  re-declaration of a shared type is a review finding.

## Procedure

1. **Parse, don't validate.** A validator asks "is this input well
   formed?" and hands back the SAME type it received — the proof lives in a
   boolean, and nothing stops a caller from using the value without the
   check, or checking it in the wrong order. A parser asks it with a TYPE:
   `unknown` data enters only at the program's edges, where a schema
   transforms it once into a domain type the rest of the code can trust.
   Downstream functions take the parsed type and never re-check it;
   invalid data becomes impossible to express, not merely detected. A
   function that accepts a bare `string` and validates it is wrong-shaped —
   parse it into the domain type at the boundary instead.
   Check: `unknown` appears in changed files only inside edge parsers.
2. **No type-breaking constructs.** `as X`, `as any`, and `as never` are
   prohibited in new code, and `unknown` never propagates past the parsing
   edge. Fix the declaration or add an if-statement type guard — the guard
   message includes the value id, so the failure names the culprit.
   Parameter annotations are annotations, not casts.
   Check: the changed files contain no `as` casts and no `unknown` beyond
   edge parsers.
3. **Explicit typing.** Exported functions and constants carry explicit
   return types; strict mode with no implicit `any`. Inference is fine for
   locals — the public surface is typed by hand, the internals lean on it.
   Check: every exported signature names its return type.
4. **One function, one responsibility, read top to bottom.** Name by the
   module's existing convention — audit sibling names before coining a new
   verb. Size: a function fits on one screen; split at a real responsibility
   seam, not an arbitrary line count. Shape: guard clauses first, then a
   single linear main path — no mid-function pivots between concerns, no
   nesting beyond two levels. Style: prefer pure data-in/data-out
   transforms; mutation stays local to one function, never shared state.
   Comments: prohibited by default — if a comment seems needed, the code
   failed to explain itself; extract a well-named sub-function or
   variable instead. The only survivors are the closed classes in
   `sks-edit` references/text.md (workaround trick,
   algorithm source, external service error quirk, non-obvious invariant) —
   facts unreachable from the repository, one line each.
   Check: a new function reads linearly from top to bottom and does one
   thing the name states, with no comments.
5. **Schema-first inputs.** Every input shape gets one schema; derive types
   from it instead of hand-writing parallel interfaces. A schema with
   transforms yields the INPUT type from infer-request helpers — alias the
   post-transform value with `z.infer<typeof XxxSchema>`.
   Check: no hand-written interface duplicates a schema's output shape.
6. **No import aliases; fix the source instead.** An aliased import
   (`import { X as Y }`, or a path alias like `@/utils` re-pointed at a
   local name) hides where a value actually comes from and usually papers
   over a real defect: a name collision means two things share one concept
   (rename one), an awkwardly long qualified name means the export is
   misnamed (rename the export at its module), a re-export shim means a
   dependency points the wrong way (import from the owning module).
   First search for a shape that needs no alias — importing the module
   namespace, de-`export`ing an internal, or merging duplicate
   declarations. When a genuine, unfixable collision remains (generated
   types, a third-party name you cannot rename), alias narrowly with a
   comment naming the collision — that exception note is the structural
   why comments are reserved for.
   Check: changed files contain no `import ... as` and no ad-hoc path
   aliasing; every remaining alias names its collision in a comment.
7. **Test business-critical paths, nothing more.** Name the critical paths
   first — data integrity, auth, sync correctness, anything that costs
   money or loses data — and hold them at ≥80% coverage. Skip tests that
   re-assert types, getters, or framework wiring; excessive testing is its
   own YAGNI violation. Behavior spanning an external system (API,
   database, vault) gets an e2e test against the real or containerized
   system, not another mock layer: mocks assert your assumptions, e2e
   asserts the system. Gate environment-dependent e2e on an env var.
   Check: changed critical paths carry tests; no spec exists that only
   re-states a type or mock wiring. Tests stop at the module's
   responsibility: behavior owned by a dependency (another module, a
   library, framework wiring) is tested where it lives — here only the
   interaction contract is asserted, with the dependency stubbed at the
   boundary.
8. **Contain format and lint drift.** Fix-mode lint and format mutate
   unrelated files. After every run, diff your scope and restore everything
   outside it; pre-existing errors in untouched files are trunk drift —
   report them, never fix them inside your PR.
   Check: `git diff --stat` or `git status --short` lists only intended files.

## Pitfalls

- A reviewed regex can be correct-but-scary; `new URL().href` plus a
  literal `.replace(/\/+$/, '')` keeps the behavior and kills the
  backtracking class. No super-linear regex on untrusted input.
- An import alias is a code smell, not a convenience: when a change seems
  to need `import { X as Y }`, first find the shape that avoids it —
  rename the colliding export, import the module namespace, or un-export
  the internal — and only alias a genuinely unfixable third-party
  collision, with a comment naming it.
- Renaming or reshaping a shared type silently breaks consumers: grep the
  callers first (`graft callers` where the graph is indexed).

## Verification

```bash
grep -rnE '\bas\s+(any|never|[A-Z])' <changed dirs>  # no casts
grep -rn ': unknown' <changed dirs>                   # edge parsers only
grep -rnE 'import\s+\{[^}]*\bas\b' <changed dirs>     # no import aliases
git diff --stat origin/main..HEAD              # only intended files
npx tsc --noEmit                                      # no new errors vs trunk
```

## See also

- `sks-review` — applies these rules as findings during review.
- `sks-dev` — the shipping loop this content plugs into.

## Strictness and type design

Load when designing types, generics, or module boundaries, or when
touching `tsconfig.json`. The compiler is most useful when it can prove
the program's shape: push the type system to do real work instead of
fighting it, and when a type error resists a reasonable annotation,
change the design, not the flag.

- **Strict baseline.** `strict: true` plus `noUncheckedIndexedAccess`,
  `exactOptionalPropertyTypes`, `noImplicitOverride`, `noUnusedLocals`,
  and `noUnusedParameters`. Noise from `noUncheckedIndexedAccess` is a
  signal to lift the element into a local and prove it exists, never a
  reason to drop the flag.
- **Discriminated unions are the default state machine.** A value in
  several shapes gets a literal `kind` field and an exhaustive switch
  whose default asserts `never`: a missing branch becomes a compile
  error, never a runtime fallback. String-literal unions beat `enum` —
  the same safety without the reverse-mapping footgun.
- **Interfaces for extensible object shapes; `type` for unions,**
  tuples, and mapped types. A god interface modeling several unrelated
  shapes splits into a discriminated union.
- **Readonly by default.** A parameter the function does not mutate is
  `readonly` or `ReadonlyArray`; updates build a new value with
  spread. In-place mutation stays the exception the exemplar proves.
- **Brands at boundaries.** When two IDs or units must not be
  confused, brand them with a phantom field, and keep the validating
  cast inside the module that validates: a cast that bypasses a check
  you did not perform is where shape bugs are born.
- **Generics carry the caller's type.** When a value's type depends on
  what the caller supplies, make it generic and constrained; never
  flatten to `unknown` and cast at every call site. A function with
  several knobs takes one options object, and a knob the function
  genuinely depends on is required — an all-optional object silently
  swallows a call-site typo.
- **Keep type machinery inside boundary modules.** Type-level
  gymnastics are free at runtime and costly in clarity; a mapped or
  conditional type is not exported as the public surface.
- **The public type contract is asserted.** `satisfies` validates a
  value's shape without widening its literal types, and `expectTypeOf`
  pins the exported signature: a type that silently loosens is a
  regression.
- **Modules expose a deliberate surface.** Named exports over default
  exports; consumers import the module that owns the type, not deep
  internals. A type both sides need lives in a contract module neither
  implementation imports; a barrel that loads everything is banned,
  and a circular import means the boundary folds upward.

Check: new public types compile under the strict baseline, every union
switch ends in an assert-never default, and the change grows no barrel
re-export.

## Error handling

Load when authoring failure paths: error types, retries, or
user-facing messages.

- **Errors are part of the API contract.** A domain error hierarchy
  carries a stable `code` field; callers branch on the code, never on
  the message string.
- **Expected failures belong in the return type.** Not-found,
  validation, and conflict return a discriminated `Result` union;
  exceptions stay for the unexpected. A silent `catch {}` hides a
  failure the caller assumed was handled.
- **Every failure is a rejection.** An `async` function surfaces throws
  as rejections even before the first `await`; a non-`async` function
  returning a promise can throw synchronously and forces callers to
  handle two error shapes.
- **Rewrapping preserves the cause.** `new Error(message, { cause })`
  keeps the original chain; stringifying the error and losing it loses
  the diagnosis.
- **Retry only transient failures.** Bounded attempts, exponential
  backoff with jitter, a capped delay. A 4xx client error is a
  verdict, not a blip.
- **Contain a failing unit at its boundary.** An independent fan-out
  settles per item — `Promise.allSettled` when one failure must not
  drop the others — and concurrency stays bounded by a pool, never
  unbounded.
- **User messages are not developer messages.** Friendly text to the
  user, full context in server-side logs: no stack trace or internal
  detail in user-visible text.

Check: every catch block handles, rethrows, or logs, every rewrap keeps
the cause, and user-facing text carries no internal detail.

## NestJS

Load when writing or reviewing NestJS modules, controllers, or specs. These
rules are the framework's discipline, not universal TypeScript law.

## Module wiring

A controller's `@UseGuards` and each service's
  `@Inject(...KEY)` must resolve from the same module's `imports` and
  `providers`; config factories register via
  `ConfigModule.forFeature(factory)`. Unit specs override guards and mock
  tokens, so missing wiring surfaces at boot, not in the suite.
  Check: every injected token has a provider in the enclosing module.
  An `overrideGuard`/token mock HIDES missing wiring: the suite passes
  while boot resolves nothing. The wiring check is read-the-module, not
  run-the-spec.

## Guard tests

Guard tests rot. Assertions on `__guards__` and reflect metadata
  re-assert permission strings that never matched at HEAD. Assert the one
  decidable check — route metadata set once — and keep `overrideGuard` only
  because the test module needs it, or drop the test.

## Vitest

Load when writing or reviewing vitest specs that use `mockDeep` or faker,
or when a fix's proof rests on a control that must go red. The first rules
are the libraries' discipline, not universal TypeScript law.

## Doubles and fixtures

Doubles are `mockDeep`; fixture values come from faker, never a static
  `const user = {...}` literal; fixtures are typed against the real
  exported shapes, never cast; setup lives in `beforeEach` or a util, never
  at describe scope; `mockResolvedValueOnce` sequencing replaces casts in
  async tests — queue return values in call order.

## Red controls

A red control has to be red at the assertion under test. When the
  control is "restore the original code and watch the new spec fail", the
  original code runs PAST the new guard into reads the fixture never
  mocked, and fails on a lookup miss (an `undefined` row → "not found")
  instead. Complete the fixture for that path (`findFirst`, `findUnique`,
  the relations the original reaches) until the control fails on the
  exact defect (`promise resolved … instead of rejecting`). Instrument
  with a temporary `console.error` at the guard — a filtered `console.log`
  is invisible in the report and reads as "not reached".

- A wrapper that rolls back or cleans up must let real failures through:
  an error handler that swallows everything turns every test green. Prove
  the wrapper by making one expectation fail and reading the red report.

## Zod

Load when writing or reviewing zod schemas or env config. These rules are
the library's discipline, not universal TypeScript law.

- Env config flows through a zod object with `.coerce`, `.default()`, and a
  final `.transform()` that renames env keys to camelCase domain values;
  the schema IS the edge parser of Procedure step 1.

## Console TypeScript Rules

Load when applying the TypeScript practices in the cloud-pi-native/console
repository.

## Where the rules come from

- The no-`as` constraint is a hard review rule on `apps/server-nestjs` new
  code. Verified removals: fixtures typed against real contract shapes made
  three `as never` casts in `stage.controller.spec.ts` disappear with no
  behavior change.
- `Record<string, string>` on domain data was replaced by zod schemas in the
  GitLab registry reader; the same pass made the module's types strict.

## Repo-specific shape

- The edge-parse pattern is concrete here: `ZodValidationPipe` plus exported
  contract schemas parse HTTP input at the controller; services receive
  typed domain values and never re-validate them.
- Contracts export named zod schemas plus type aliases; controllers and
  services import `SomeQuery`/`SomeBody`/`SomeResponse` types and pass the
  exported schema to `ZodValidationPipe`.
- Env config: `registerAs` plus a zod object; the module registers the
  factory with `ConfigModule.forFeature(factory)` and services inject
  `@Inject(factory.KEY)`.
- Config transforms: `GITLAB_URL: z.string().url().transform(normalizeUrl)`
  with `normalizeUrl = (s) => new URL(s).href.replace(/\/+$/, '')` — the
  CodeQL ReDoS comment attached to the earlier hand-rolled regex version.
- Frozen zod 3 graph: `apps/server` consumes zod-3 `@ts-rest` contracts, so
  zod 4 stays isolated to `apps/server-nestjs`. Never bump zod in shared
  packages as a drive-by.
- `pnpm lint` is `eslint --fix`: it can auto-delete an unused import in an
  unrelated file, which then rides into the commit. After every lint run,
  `git restore --source=origin/main -- <stray-file>` and re-check
  `git diff --stat origin/main..HEAD` before pushing.
- The full unit suite needs the app's `.env` (gitignored; copy it from the
  main checkout) or `plugin.module.spec` dies on `DB_URL` undefined —
  environmental, not a diff defect. The vitest e2e specs under
  `<app>/test/` need the same file plus `E2E=1` and a live DB, and no
  workflow exports `E2E` (grep `.github/workflows` to re-check): CI skips
  them, so their evidence is always a local run.
- `<app>` is `apps/backend` in a current checkout and `apps/server-nestjs`
  in an older one — `ls apps` before reusing a path from an older note.
- Realigning an old PR: grep the current shared packages for existing
  types/schemas first — a PR-local interface re-declaring an existing
  `@cpn-console/shared` type is a review finding. Keep tests in the repo's
  proven pattern (`Test.createTestingModule` plus token `useValue` mocks),
  and keep old behavior only where it matches live parity — verify against
  the legacy source in `apps/server/src/resources/*/business.ts`.
- Before renaming a method, grep the whole tree for the OLD symbol name
  (service + spec files in the same grep): renames land in both, and a
  missed spec reference surfaces only as a vitest suite-load failure.
- A behavior-parity claim on legacy display logic ("the frontend faked this
  row before X existed") must be checked with `git log -S '<literal>' --
  <path>` before repeating it in a PR body or to the user — the construct
  often predates or postdates the era it is attributed to, and the
  archaeology changes the correct edit.
- `apps/server` is frozen: never modernize its TypeScript, including bug
  fixes.
