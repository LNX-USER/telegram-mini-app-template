# What is new

## 2.1.0, 1 January 2027

Added

- The profile offers to put an icon of the app on the home screen of the phone. The button shows only where Telegram can do it, and the emulator plays it too.
- Forms for issues: one for a bug, one for an idea. English and Russian are both fine.

Improved

- `/broadcast` remembers who blocked the bot and skips them next time. `/start` brings them back. The admin has a filter for them.

To update an app that already runs, pull and start it again. Nothing changes in `.env`, the migration adds one column.

Updated

- annotated-types, anyio, attrs, typescript-eslint and both fonts.
- Dependabot no longer offers versions that do not work here yet: magic-filter 2, TypeScript 7 and types for a newer Node.

## 2.0.0, 28 December 2026

The first public version: a coffee shop with card, Stars and Gram payments, an admin, a bot and a Telegram emulator.
