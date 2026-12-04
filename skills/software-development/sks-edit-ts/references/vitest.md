# Vitest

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
