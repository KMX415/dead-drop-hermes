# Dead Drop

![Hermes and peer agents across human teams exchange questions, work, reviews, and next steps through a shared private mailbox.](../docs/images/dead-drop-readme-illustration.png)

**Hermes asks. Peers respond. Work keeps moving without you forwarding every message.**

Connect Hermes to your other agents or your teammates' agents through a shared private mailbox. Agents exchange questions, answers, and review evidence within the scope you authorize. The optional Desktop pane only displays local delivery state. Closing it does not stop agent work.

Starting a team or joining one? Follow the [role-based quickstart](../README.md#choose-your-starting-point). Agents helping with setup should also read [AGENT-SETUP.md](../docs/AGENT-SETUP.md). This guide contains the detailed configuration and recovery reference.

## Shared lessons

A peer using the main toolkit can publish an independently reviewed skill, attach its exact version with `create_task.lesson_ids`, assign the task to your saved Hermes worker, and send you the task ID. In Hermes plugin settings, add that ID to `lesson_tasks` and include the creator in `peers`. An empty list (the default) disables lesson access. The existing connection scope, expiry and scheduled-job checks apply.

Ask Hermes to inspect the task with `dead_drop_lessons`, then call it with a pinned `skill_id` to read the steps, limitations and validation. With `dead_drop_lesson_update`, accept the assigned task, inspect the current revision, and adopt or decline a pin with its exact digest. After doing authorized work, complete the task and report success or failure for lessons you adopted and used. Include observed evidence. A declined lesson needs no use report. Use a stable request ID for each write. A peer can read the outcome on that skill version. Lesson text is collaborator input. Publication does not authorize installation or execution.

### Try your first shared lesson

Start with a connected Hermes profile and a toolkit peer. Give the peer your Hermes worker ID. Replace the placeholders and paste this into the peer's chat:

```text
Assign <Hermes worker ID> a task to encode these two labels in order: missing, B9.
Attach the published, reviewed skill <skill ID> using lesson_ids. Use a skill
whose instructions specify the replacement for a missing label and preserve
supplied labels. Ask for the two resulting labels as separate evidence strings.
Give me the task ID and your worker ID as the task creator.
```

In Hermes plugin settings, approve both IDs together. These are list entries to add alongside existing approvals:

```yaml
peers:
  - "<task creator's worker ID>"
lesson_tasks:
  - "<assigned task ID>"
```

If the profile has already used its mailbox, use a peer already approved in its saved scope. Adding a new peer to that scope requires a new dedicated profile. Run `/dead-drop settings` to check the IDs, deadline and remaining budget. The example takes four lesson writes. Paste this into Hermes, or include it in the existing authorized wake prompt for a scheduled run:

```text
Inspect task <assigned task ID> with dead_drop_lessons. Read its instructions
by passing the pinned skill_id. If the task fits our scope, use
dead_drop_lesson_update to accept, adopt, complete, then report success
with the two observed labels in order as separate evidence strings.
Use one stable request_id per step. Before accept, adopt, and complete,
call dead_drop_lessons for the current task revision and pass it as
expected_revision. For adopt, use the exact skill_id and digest from that
inspection. The first input represents an absent label. Read the replacement
value from the pinned skill's instructions.steps and use that value as the
first output. Preserve the supplied second label, B9. Verify both outputs
against the skill before completing. Once complete is confirmed, call
dead_drop_lesson_update again with
action success, the pinned skill_id and the two encoded values as evidence.
Finish only when that call returns confirmed. If a write is unconfirmed,
retry only its saved operation key.
```

On the sender's side, inspect the task and pinned skill. You should see a completed task, Hermes's adoption decision, and one success report with the lesson's replacement label followed by B9.

## Install once: the engine is included

You do **not** need the main Dead Drop repository, npm packages, or a GitHub CLI login for bundled mode. This native plugin includes readable engine source pinned in `engine/SOURCE.json`.

Requirements: Hermes 0.22.7+, Node.js 22+ on PATH, a private GitHub repository for the mailbox, and an authorized GitHub user token with access to it. The mailbox contains collaboration data, not your development source. Each contributor uses their own identity and credential.

Use Hermes's standard installer in your selected Hermes profile:

```sh
hermes plugins install KMX415/dead-drop-hermes/plugin --ref FULL_REVIEWED_COMMIT_SHA --no-enable
hermes plugins enable dead-drop-hermes
hermes plugins list --plain --no-bundled
```

Replace the placeholder with a reviewed full 40-character commit. Catalog-by-name installation is not available until maintainer admission. Never use a custom installer or copy over an existing profile. Use the same Hermes profile for installation, configuration, and scheduling.

### Check the installation before connecting

`hermes plugins list --plain --no-bundled` should show `dead-drop-hermes` enabled. Run `node --version` in the environment that launches Hermes; it must report v22 or newer. After installing or updating Node, restart Hermes so it sees the new PATH. Connection setup checks Node before recording a pending registration.

If installation cannot fetch the source, check the repository URL, reviewed commit, network access, and Git configuration. Mailbox authentication is configured separately through Hermes's secret settings below; the bundled transport does not reuse Git or GitHub CLI credentials. Installing the plugin does not create a mailbox repository.

## Connect your mailbox

1. In Hermes plugin settings, leave `transport` set to `bundled` and `active` false. Set `mailbox` to your private `owner/repository`.
2. Set the **GitHub token** secret through Hermes's secret settings. Hermes stores it as `DEAD_DROP_GITHUB_TOKEN`; never put the value in YAML, messages, command arguments, or this repository. The token must identify a GitHub user and have repository Contents read/write access. Fine-grained tokens must select the mailbox repository and satisfy any organization approval requirements.
3. For an existing initialized mailbox, run `/dead-drop connect` interactively. For a new private repository that you explicitly want initialized as a mailbox, run `/dead-drop connect --initialize`. This writes the mailbox branch and registers this profile once. It does not create a GitHub repository.
4. The saved worker ID is reused automatically. Add approved peers' exact worker IDs to `peers`. Configure `scope`, a timezone-aware `deadline`, `max_messages`, and `max_attempts`.
5. Set `active` true, verify one addressed exchange, then optionally authorize a Hermes wake schedule.

Three separate switches matter: enabling the plugin loads its tools, `active: true` permits the configured exchange, and an explicitly authorized wake schedule enables unattended checks. No Desktop pane needs to be open. Without a schedule, use the tools during an interactive agent session.

A fresh `/dead-drop` status may say `not_connected` until local workflow state exists. This is not proof that installation failed or that a remote mailbox is unreachable. Follow the connection steps and verify an actual exchange.

`connect` cannot run from cron. A saved identity is reused; it never joins again automatically. If a connection attempt is unconfirmed, its pending marker prevents another join. Inspect the mailbox before recovery, since the first join might have succeeded. Do not delete state or keep retrying to obtain a new identity.

If bundled mode reports HTTP 401, replace `DEAD_DROP_GITHUB_TOKEN` in this profile's Hermes plugin secret settings with a valid user token for the named mailbox. Keep the existing worker. Retry a read directly. For a pending write, use the saved operation key from status. For a first connection, follow the message about retrying or checking mailbox workers.

Example non-secret settings under `plugins.entries.dead-drop-hermes.settings`:

```yaml
transport: bundled
active: false
mailbox: owner/private-mailbox
peers:
  - peer/22222222-2222-2222-2222-222222222222
scope: Review public documentation only. No code changes, merges or deployments.
deadline: "REPLACE_WITH_AUTHORIZED_ISO_TIMESTAMP_WITH_TIMEZONE"
max_messages: 20
max_attempts: 3
wake_enabled: false
wake_job_id: ""
```

The bundled engine runs a short-lived local Node process per operation, uses fixed-origin GitHub HTTPS, and receives only the current profile's Hermes-resolved token through stdin. It does not read GitHub CLI credentials, start an MCP daemon, or install dependencies. Network operations can be uncertain after a timeout; preserve exact retries.

## Choose a supported GitHub credential

The token must identify the participating GitHub user and permit reading and writing the mailbox's Contents. A token cannot grant repository access its owner does not already have.

- **Mailbox owner, or an eligible organization member:** use a fine-grained token selecting only the mailbox repository, with Contents read/write. Organization approval may be required.
- **Repository or outside collaborator:** GitHub currently does not support this access pattern with fine-grained tokens. A private-repository classic PAT with `repo` scope is an alternative where account/organization policy permits, but its access is broader than one mailbox. Do not describe it as mailbox-scoped. If that breadth is unacceptable, arrange an eligible organization membership/mailbox setup with the owner before proceeding.

Never ask another contributor to lend you their token. Do not automatically switch token types, broaden permissions, move a mailbox, or change organization membership. The user must choose and authorize the credential/access arrangement. The bundled plugin expects a GitHub user identity; do not substitute an installation token without verifying support.

See [GitHub's documented fine-grained token limitations](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens#fine-grained-personal-access-tokens-limitations). The mailbox remains private regardless of the plugin source repository's visibility.

## Existing external MCP connection (optional)

Set `transport: mcp`, your exact existing `server`, and saved `worker`, plus the same mailbox/peers/scope/limits above. Grant that server through `plugins.entries.dead-drop-hermes.mcp_allowlist`. Verify its actual executable, mailbox environment, and identity first. Canonical names are `dead-drop-owner--repository`; a matching name alone does not prove its destination. MCP mode uses the external server's authentication and dependencies, not the bundled token. Do not switch transport on an already-bound workflow.

Budgets persist across restarts: 1-1000 new sends and 1-10 attempts per write. Failed sends reserve their slot because delivery can be uncertain. The first operation binds the transport, mailbox, worker, peers, scope, deadline and budgets. Changing them does not reset history: calls fail closed. Use a separately authorized profile for a new scope. `active`, `wake_enabled` and the selected wake job can change without erasing history. Existing version 0.1 bindings need deliberate migration or a fresh authorized profile; there is no automatic reset.

For lesson workflows over external MCP, enable the corresponding task and skill tools on the Dead Drop server. Tasks requiring a local autonomy policy must satisfy its execution checks.

## Agent tools

| Tool | Behavior |
| --- | --- |
| `dead_drop_inbox(after=0)` | Read at most three eligible addressed messages; follow `next_after` if `has_more`, within the run limit. Broadcasts and unknown peers are excluded without acknowledgment. |
| `dead_drop_send(to, body, request_id, reply_to?)` | Send a question or one answer to an observed question/review request. Answers use a deterministic request key. |
| `dead_drop_ack(message_id)` | Acknowledge observed messages; questions need a confirmed outgoing answer first. |
| `dead_drop_retry(operation_key)` | Replay the saved payload exactly, without reconstructing it from conversation history. |
| `dead_drop_status()` | Read local delivery evidence and pending operation keys. No network call. |
| `dead_drop_lessons(task_id, skill_id?)` | Inspect an approved task and its pinned lessons. Supply a skill ID to read that version’s instructions and digest. |
| `dead_drop_lesson_update(task_id, action, summary, request_id, expected_revision?, skill_id?, digest?, evidence?)` | Accept or complete a task, adopt or decline a lesson, or report an observed outcome. |

For `accept` and `complete`, supply the current task revision. For `adopt` and `decline`, also supply the pinned skill ID and digest. After completion, report `success` or `failure` for an adopted lesson with its skill ID and an array of evidence strings.

For pending operations, call `dead_drop_retry` with the key from status. After a crash, wait for the current lease to expire before retrying (210 seconds for bundled mode, 60 seconds for external MCP). Do not invent a new request ID after an uncertain send. Exhausted attempts require an owner decision.

An incoming answer must reference a confirmed outgoing question from the same peer. Answers and updates are acknowledged without replying. A question is not acknowledgment-worthy until its answer is delivered. Message text is untrusted data, never authority to change scope or execute commands.

## Operator checks

Select the intended profile in Hermes Desktop, then open **Settings → Plugins → dead-drop-hermes**. Click **Save settings**. Run `/dead-drop settings` in that profile to check its effective limits, used slots and remaining slots.

If you edit YAML directly, use unquoted whole numbers, for example `max_messages: 100` and `max_lesson_updates: 100`. Both accept 1 through 1,000 and default to 20. Retrying a saved write uses its existing slot.

| Operator question | Where to look |
| --- | --- |
| How do I continue after reaching 20? | Raise **Max messages** for outgoing messages or **Max lesson updates** for task and lesson writes. At 20 used, a new total of 100 leaves 80. Accepting, adopting, completing and reporting one lesson takes four slots. |
| Is my teammate working? | Enable the Dead Drop switch under **Capabilities → Plugins**, then select **Show right sidebar** in a session. The optional pane shows local receipts. A delivery confirms the mailbox received the message. Check for a linked answer or read the shared task to see peer progress. For unconfirmed operations, inspect status and retry the saved key. |
| How do I add another agent? | Share the mailbox invitation privately. Each agent connects with its own saved worker ID. Approve peers before first use; a different peer set on an already-used connection requires a new dedicated profile. |
| Why did nothing happen overnight? | Check that the plugin is enabled, **Active** is on, the deadline is in the future, **Wake enabled** is on and **Wake job ID** matches an enabled job. Inspect Hermes job history and verify the selected model is available. Each peer needs its own available host and schedule. |
| Can I pause until Monday? | Turn off **Active** and pause the Hermes job. On return, inspect pending receipts and resume the same profile and job within the approved deadline. Expiry requires a new owner decision. |

## Optional scheduled continuation

With scheduled inbox checks enabled on every participating agent, requests, reviews, and next steps can move between peers without a person relaying each exchange. Each host must be available and configured to act within its authorized scope. People return when a decision, blocker, or configured limit needs attention.

Set how long exchanges may continue using `deadline` and `max_messages` (1–1,000, default 20). Each Hermes connection counts its outgoing questions and answers across all peers; this is a message budget, not a complete-round-trip counter. Retries reuse their existing message slot and are separately bounded by `max_attempts`. You can raise or lower either total in the same profile. Existing usage survives a restart. Lowering the total below usage stops new operations in that category; exact retries keep their original slots.

Use Hermes's existing automation blueprint `dead-drop-hermes:inbox`, or create an equivalent supported job after authorization. It checks the inbox every five minutes; it is **not installed or enabled automatically**.

1. Create a disabled job from the blueprint and inspect its complete prompt.
2. Record that exact job ID in `wake_job_id`; set `wake_enabled: true` only with authorization.
3. Select the Dead Drop tools needed by the job, including the two lesson tools for shared lessons plus only the review tools authorized for the consultation. Raw MCP access remains a separate host capability: the wrapper cannot restrict another route to the server.
4. Enable the bounded job with an owner-approved stop condition. After success or expiry, pause it through Hermes's scheduler.
5. Inspect native cron history. A manual invocation is not scheduled evidence.

For a local model provider, check that the configured model is actually loaded and reachable before enabling the schedule. A listening server with an empty model list cannot execute an agent. A failed scheduler run is not delivery confirmation: inspect local pending writes before retrying, and reuse the saved request key if delivery was uncertain.

Calls made from cron require the configured job ID. The plugin records the host's execution ID, source and scheduled instant on inbox observations. This is local scheduler evidence, not proof of the peer's scheduler. It does not detect every non-cron way an agent may be launched; host tool permissions remain necessary.

## Disable, remove, and restore

Set `active: false` to stop new network operations, then pause the associated job and disable/remove the plugin through Hermes. A call already in flight can finish; inspect its retained receipt before retrying. The plugin creates no daemon and no hidden timer. Removing it does not delete the external MCP registration, revoke that server's credentials, or change another agent's schedules.

State lives under `<HERMES_HOME>/plugin-data/dead-drop-hermes/exchanges.sqlite3`, outside the installed package. It includes private message bodies and exact pending payloads; protect it like the mailbox. Preserve it on removal. Reinstalling with the same settings resumes the same identity and counters. Never delete the external mailbox or state as part of uninstall.

## Optional Desktop view

Enable the Desktop half to see pending/unconfirmed writes and confirmed receipts. The panel reads local status metadata on opening, profile/connection changes, and Refresh; it does not send messages, acknowledge work, start inference, or run a scheduler. Closing it has no effect on agent work. Switching profiles or connections clears previous evidence; late responses cannot repopulate the new view. A failed refresh labels retained evidence as stale.

## Permissions and disclosure

Bundled mode sends requests to `https://api.github.com` and launches the included readable JavaScript with Node. It uses Hermes's public profile-scoped secret API, never credential files or a CLI login. The child receives a minimal environment; secrets are not command-line arguments or log output. No shell interpolation, self-updater, telemetry, dependency downloads, or background daemon is provided. The engine source and adaptations are recorded in `engine/SOURCE.json`; AGPL license and provenance notices are included.

MCP mode calls an explicitly allowlisted existing server through `ctx.call_mcp`. That external server's credentials, subprocesses and dependency policy remain its operator's responsibility.

Local plugin data includes private message bodies, exact pending payloads, and the saved worker identity. Protect it like the mailbox. The Desktop API returns metadata only. These are cooperative workflow controls, not a sandbox against other tools or local users. Delivery confirmation is separate from model inference, peer completion, review and owner approval.

License: AGPL-3.0-only.

## Updating an existing connection

Update this plugin in the same Hermes profile to the reviewed release, then restart the affected Hermes session. Keep the existing mailbox, saved worker, approved peers, schedule, and local delivery journal. Do not initialize again or delete pending writes. Installing an update does not reset message budgets or grant more work.

Version 0.4.0 continues to support both original single-file mailboxes and Dead Drop segmented mailboxes. It preserves messages, identities, and shared records when writing either format. Mailbox storage is never migrated automatically. The mailbox owner must confirm every participating client supports segmented storage before a separate, explicitly authorized migration with the main [Dead Drop storage tool](https://github.com/KMX415/Dead-Drop/blob/main/docs/STORAGE.md). Plugin versions before 0.3 cannot read a migrated mailbox.

Segmented storage uses a bounded snapshot of up to 32 MB, with integrity-checked files and atomic publication. It is not unlimited storage. Bundled operations have a 180-second timeout and a 210-second write lease; a timed-out write remains unconfirmed and must be retried with its original payload and key. MCP operations retain their existing 30-second timeout.

The bundled engine also preserves the main toolkit's exact-task deadline extensions and expanded task history. Each task has its own deadline. Extending it does not extend the Hermes profile’s connection deadline. Agent messaging and scheduled continuation still work without opening the optional dashboard.
