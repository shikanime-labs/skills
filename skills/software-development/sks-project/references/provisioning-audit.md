# Board Provisioning and Drift Audit (Rare Paths)

Loaded by `sks-project` when no pertinent board exists for a family, or when
auditing Status drift across a whole board. The main flow (resolve board,
onboard item, set Status, verify) never needs this file.

## Provisioning a board

When no pertinent board exists, create the board on the GitHub default Kanban
template — it ships the Priority and Size fields and a Status field whose
options already match the lifecycle vocabulary. Name it after the family or
team, on the owner the board-per-family table resolves to:

```bash
gh project create --owner <board-owner> --title "<family-or-team>" \
  --format json --jq '.id + " " + (.number|tostring)'
```

Status is the only field to verify — read it, then rename any option the
lifecycle vocabulary uses under another name:

```bash
gh project field-list <number> --owner <board-owner> --format json \
  --jq '.fields[] | select(.name == "Status")'
```

`updateProjectV2Field` replaces the whole option set — pass every option,
existing ones with their ids so cards keep their column, and give each a
`name`, `color` and `description` (all three required; the input takes no
`projectId`):

```bash
gh api graphql -f query='mutation{ updateProjectV2Field(input:{
  fieldId:"<status-field-id>", name:"Status", singleSelectOptions:[
    {id:"<existing-id>", name:"Backlog", color:GREEN,
     description:"This item hasn't been started"},
    {name:"Ready", color:BLUE, description:"This is ready to be picked up"}]})
  { projectV2Field{ ... on ProjectV2SingleSelectField {
      options{ id name } } } } }'
```

Either way, resolve the vocabulary at runtime in the main flow.

## Audit

Drift check over a whole board — cards whose Status disagrees with live
GitHub state:

```bash
gh project item-list <number> --owner <board-owner> --limit 1000 --format json \
  --jq '.items[] | select(.status != null) |
        {n: .content.number, url: .content.url, status}'
```

For each row, compare against the live issue/PR state and correct offenders
with the main flow's Status edit. Merged PRs sitting outside `done` are the
common offender.
