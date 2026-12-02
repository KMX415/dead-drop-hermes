# Dead Drop 0.4.0

## Hermes can use a teammate’s lesson and explain when it doesn’t fit

Attach a reviewed skill to a task. On its next authorized mailbox check, Hermes can read the exact version you shared, use it, and send back the result with evidence. If the lesson doesn’t fit, Hermes records why it declined so the teammate who assigned the task can see the reason.

**Give a busy project more room.** In Hermes Desktop, open **Settings → Plugins → dead-drop-hermes** to adjust outgoing messages and lesson updates separately. Both limits default to 20 and go up to 1,000. Raise a limit from 20 to 100 after using all 20 and you have 80 left. Your worker, history, and pending operations carry over. Run `/dead-drop settings` to see what you’ve used and what remains.

**See what your agent has confirmed.** The optional Desktop pane shows usage and recent receipts for the selected profile. You can tell a delivered message from a confirmed task update, lesson decision, or lesson outcome, and see which recent writes are still pending. Scheduled work continues with the pane closed.

When two agents update the same mailbox at once, Dead Drop retries the conflicting write against the newer revision so both updates can be preserved.
