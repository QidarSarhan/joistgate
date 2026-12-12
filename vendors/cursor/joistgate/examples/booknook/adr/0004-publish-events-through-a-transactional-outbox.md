# Publish events through a transactional outbox and a message queue

- Status: accepted
- Deciders: platform team
- Date: 2026-11-13

## Context and Problem Statement

Orders, payments and the ledger exchange events. An event must never be lost when the queue is down, and never be published for a change that rolled back.

## Decision Drivers

- No lost or phantom events
- Ability to retry and to inspect failed messages

## Considered Options

- Transactional outbox table relayed to RabbitMQ
- Publish directly to the queue inside the request
- Change-data-capture from the database log

## Decision Outcome

Chosen option: "Transactional outbox table relayed to RabbitMQ", because the event is committed in the same transaction as the state change and a worker relays it. Messages that fail repeatedly move to a dead-letter queue for inspection.

### Positive Consequences

- Events survive queue outages.
- Failed messages are visible in the dead-letter queue.

### Negative Consequences

- Consumers see events slightly later than the commit.
- The relay worker and the outbox table need monitoring.

## Pros and Cons of the Options

### Transactional outbox table relayed to RabbitMQ

- Good, because it is simple and atomic with the state change.
- Bad, because it adds a relay process.

### Publish directly to the queue inside the request

- Good, because there is no relay.
- Bad, because a crash between commit and publish loses the event.

### Change-data-capture from the database log

- Good, because application code stays untouched.
- Bad, because it adds heavy infrastructure for a small team.
