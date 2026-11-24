# MongoDB Activity Logging: Consistency and Failure Handling

## 1. Purpose

The Smart Campus Management System uses MySQL as its authoritative relational database and MongoDB to store activity history associated with complaints.

MySQL stores the current complaint state and relational records, including complaint assignments. MongoDB stores append-oriented events describing significant actions in a complaint's lifecycle.

This document records the current consistency model and its known limitations.

## 2. Data ownership

### MySQL — authoritative state

MySQL is the source of truth for:
- Complaint details and current status.
- Complaint category, priority, and location references.
- Student and staff relationships.
- Current and historical complaint assignments.
- Other relational records and constraints.

A complaint's current state must be read from MySQL.

### MongoDB — activity history

MongoDB stores complaint activity events, including:
- `COMPLAINT_CREATED`
- `COMPLAINT_ASSIGNED`
- `COMPLAINT_REASSIGNED`
- Status changes, including resolution and reopening.
- Category or priority changes, where supported.
- Other authorized staff or administrator actions that are explicitly logged.

An event records information such as the complaint ID, event type, acting user ID, timestamp, and event metadata.

MongoDB is not authoritative for a complaint's current state. It is used to display the complaint activity timeline.

Complaint descriptions, comments, and attachments are not stored in the activity collection.

## 3. Current write sequence

For operations that change complaint state, the current implementation follows this general sequence:

1. Validate the request and the actor's authorization.
2. Apply the relational change in MySQL.
3. Commit the MySQL transaction.
4. Attempt to append the corresponding activity event to MongoDB.

The MySQL commit is the point at which the complaint-state change becomes authoritative.

MongoDB event logging is best-effort and happens after the MySQL transaction commits. A failure to write the activity event does not roll back the already-committed MySQL change.

## 4. Consistency implications

The two databases do not participate in a distributed transaction. The system therefore does not guarantee atomic consistency across MySQL and MongoDB.

A possible failure scenario:

1. A staff member changes a complaint's status.
2. MySQL successfully commits the new status.
3. The application attempts to write the corresponding MongoDB event.
4. MongoDB is unavailable or the event write fails.

In this scenario:
- The complaint's new status remains saved in MySQL.
- The authoritative state change has succeeded.
- The corresponding event may be absent from MongoDB.
- The activity timeline may therefore be incomplete.

Writing the event after the MySQL commit avoids recording an activity event for a relational change that subsequently rolls back.

This design prioritizes the integrity of the authoritative relational state over guaranteed completeness of the activity timeline.

## 5. Operational expectations

- Use MySQL to determine a complaint's current status, priority, category, location, or assignment.
- Use MongoDB to display the recorded activity timeline.
- Do not infer the current complaint state solely from the latest MongoDB event.
- If an activity event appears to be missing, compare the complaint's MySQL state with its MongoDB activity records.
- Treat a missing event as a possible logging failure, not as proof that the corresponding MySQL operation did not happen.

## 6. Known limitation

The current implementation does not include a transactional outbox, automatic retry queue, or reconciliation job for failed activity writes.

A MongoDB write failure after a successful MySQL commit can therefore result in a permanently missing activity event unless it is identified and repaired through a separate operational procedure.

This is an accepted limitation for the current prototype. It should be reconsidered before relying on the activity timeline for audit-critical, compliance-critical, or other use cases requiring guaranteed event delivery.

## 7. Future improvement: transactional outbox

A transactional outbox is the preferred direction if reliable activity-event delivery becomes a requirement.

A possible future design:

1. Within the same MySQL transaction as the complaint update, insert an outbox record describing the activity event.
2. Commit the complaint update and outbox record atomically in MySQL.
3. Run a background worker that reads pending outbox records and writes corresponding events to MongoDB.
4. Mark successfully delivered records as processed.
5. Retry failed deliveries with bounded backoff and operational visibility.
6. Make delivery idempotent so retries do not create duplicate activity events.

This ensures that the intent to publish an event is committed atomically with the relational state change. MongoDB delivery remains asynchronous, but failed deliveries can be retried without losing the event.

A reconciliation mechanism could compare outbox records with delivered events and identify records that remain pending or failed.

The outbox, retry worker, idempotency handling, and reconciliation process are **not implemented** in the current prototype.

## 8. Summary

The current architecture separates responsibilities:

- **MySQL:** authoritative complaint state and relational integrity.
- **MongoDB:** best-effort, append-oriented complaint activity history.

This is sufficient for the current prototype and its demonstrated complaint workflow, provided the possibility of missing MongoDB activity events is understood and documented. If activity history must become a reliable audit record, implement a transactional outbox and delivery/reconciliation process before making that guarantee.
