# -*- coding: utf-8 -*-
"""Comprehensive State Machine & Task Dispatch Tests (Prompt 05 & Prompt 06)."""

import json
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
from tools.orchestrator_dispatcher import OrchestratorEngine, TaskState


@pytest.fixture
def temp_engine(tmp_path):
    return OrchestratorEngine(data_dir=tmp_path)


class TestOrchestratorDispatcherAndKanban:
    def test_create_task_requires_acceptance_criteria(self, temp_engine):
        with pytest.raises(ValueError, match="acceptance_criteria"):
            temp_engine.create_task(
                title="Test Task",
                objective="Test Objective",
                assigned_agent="backend-engineer",
                acceptance_criteria=[],
            )

    def test_create_task_enters_backlog_with_audit_event(self, temp_engine):
        task = temp_engine.create_task(
            title="Implement User Verification",
            objective="Ensure OTP verification passes unit tests",
            assigned_agent="backend-engineer",
            acceptance_criteria=["OTP generated", "Email dispatched", "Verified against DB"],
            priority="P1",
        )
        assert task.current_state == TaskState.BACKLOG.value
        assert task.task_id.startswith("TSK-")

        # Verify audit event written
        audit_lines = temp_engine.audit_file.read_text(encoding="utf-8").strip().splitlines()
        assert len(audit_lines) == 1
        event = json.loads(audit_lines[0])
        assert event["task_id"] == task.task_id
        assert event["to_state"] == TaskState.BACKLOG.value

    def test_idempotent_task_creation(self, temp_engine):
        task1 = temp_engine.create_task(
            title="Idempotent Task",
            objective="Objective A",
            assigned_agent="backend-engineer",
            acceptance_criteria=["Criterion 1"],
            idempotency_key="UNIQUE-KEY-12345",
        )
        task2 = temp_engine.create_task(
            title="Idempotent Task",
            objective="Objective A",
            assigned_agent="backend-engineer",
            acceptance_criteria=["Criterion 1"],
            idempotency_key="UNIQUE-KEY-12345",
        )
        assert task1.task_id == task2.task_id
        summary = temp_engine.get_kanban_summary()
        assert summary["total_tasks"] == 1

    def test_full_governed_lifecycle_to_done(self, temp_engine):
        task = temp_engine.create_task(
            title="Lifecycle Test",
            objective="Full transition test",
            assigned_agent="backend-engineer",
            acceptance_criteria=["Criterion 1"],
        )
        tid = task.task_id

        # BACKLOG -> READY
        temp_engine.transition_state(tid, TaskState.READY, "orchestrator", "Task decomposed")
        # READY -> QUEUED
        temp_engine.transition_state(tid, TaskState.QUEUED, "orchestrator", "Enqueued in agent dispatch queue")
        # QUEUED -> ASSIGNED
        temp_engine.transition_state(tid, TaskState.ASSIGNED, "orchestrator", "Assigned to backend-engineer")
        # ASSIGNED -> RUNNING
        temp_engine.transition_state(tid, TaskState.RUNNING, "backend-engineer", "Worker started session")
        # RUNNING -> REVIEW
        temp_engine.transition_state(tid, TaskState.REVIEW, "backend-engineer", "Submitted code for QA review")
        # REVIEW -> VERIFIED (Independent reviewer)
        temp_engine.transition_state(tid, TaskState.VERIFIED, "qa-lead", "Passed 5x regression tests", evidence_ref="EVD-TEST-999")
        # VERIFIED -> DONE (Orchestrator completion)
        done_task = temp_engine.transition_state(tid, TaskState.DONE, "orchestrator", "Owner approved closure", evidence_ref="EVD-TEST-999")

        assert done_task["current_state"] == TaskState.DONE.value
        assert "EVD-TEST-999" in done_task["evidence_refs"]

    def test_done_without_verified_is_prohibited(self, temp_engine):
        task = temp_engine.create_task(
            title="Bypass Attempt",
            objective="Attempt to bypass QA review",
            assigned_agent="backend-engineer",
            acceptance_criteria=["Criterion 1"],
        )
        tid = task.task_id
        temp_engine.transition_state(tid, TaskState.READY, "orchestrator", "Ready")
        temp_engine.transition_state(tid, TaskState.QUEUED, "orchestrator", "Queued")
        temp_engine.transition_state(tid, TaskState.ASSIGNED, "orchestrator", "Assigned")
        temp_engine.transition_state(tid, TaskState.RUNNING, "backend-engineer", "Running")

        # Attempt RUNNING -> DONE directly (must be rejected)
        with pytest.raises(ValueError, match="Illegal transition"):
            temp_engine.transition_state(tid, TaskState.DONE, "backend-engineer", "Done without QA", evidence_ref="EVD-FAKE")

    def test_done_without_evidence_is_prohibited(self, temp_engine):
        task = temp_engine.create_task(
            title="Evidence Missing",
            objective="Test missing evidence",
            assigned_agent="backend-engineer",
            acceptance_criteria=["Criterion 1"],
        )
        tid = task.task_id
        temp_engine.transition_state(tid, TaskState.READY, "orchestrator", "Ready")
        temp_engine.transition_state(tid, TaskState.QUEUED, "orchestrator", "Queued")
        temp_engine.transition_state(tid, TaskState.ASSIGNED, "orchestrator", "Assigned")
        temp_engine.transition_state(tid, TaskState.RUNNING, "backend-engineer", "Running")
        temp_engine.transition_state(tid, TaskState.REVIEW, "backend-engineer", "Review")
        temp_engine.transition_state(tid, TaskState.VERIFIED, "qa-lead", "Verified", evidence_ref="EVD-001")

        # Attempt VERIFIED -> DONE without evidence_ref
        with pytest.raises(PermissionError, match="evidence_ref"):
            temp_engine.transition_state(tid, TaskState.DONE, "orchestrator", "Done without evidence", evidence_ref=None)

    def test_shared_resource_locking(self, temp_engine):
        task1 = temp_engine.create_task(
            title="Task 1",
            objective="Modifies database models",
            assigned_agent="database-engineer",
            acceptance_criteria=["Criterion 1"],
            shared_resources=["data/vault.db"],
        )
        task2 = temp_engine.create_task(
            title="Task 2",
            objective="Also modifies database",
            assigned_agent="backend-engineer",
            acceptance_criteria=["Criterion 2"],
            shared_resources=["data/vault.db"],
        )

        # Move task1 to RUNNING
        temp_engine.transition_state(task1.task_id, TaskState.READY, "orchestrator", "Ready")
        temp_engine.transition_state(task1.task_id, TaskState.QUEUED, "orchestrator", "Queued")
        temp_engine.transition_state(task1.task_id, TaskState.ASSIGNED, "orchestrator", "Assigned")
        temp_engine.transition_state(task1.task_id, TaskState.RUNNING, "database-engineer", "Lock acquired")

        assert "data/vault.db" in temp_engine.active_locks

        # Attempt to run task2 sharing the same resource
        temp_engine.transition_state(task2.task_id, TaskState.READY, "orchestrator", "Ready")
        temp_engine.transition_state(task2.task_id, TaskState.QUEUED, "orchestrator", "Queued")
        temp_engine.transition_state(task2.task_id, TaskState.ASSIGNED, "orchestrator", "Assigned")
        t2_res = temp_engine.transition_state(task2.task_id, TaskState.RUNNING, "backend-engineer", "Try run")

        # Task2 must be held in QUEUED due to lock contention!
        assert t2_res["current_state"] == TaskState.QUEUED.value

        # Once task1 finishes and moves to REVIEW, the lock is released
        temp_engine.transition_state(task1.task_id, TaskState.REVIEW, "database-engineer", "Finished editing DB")
        assert "data/vault.db" not in temp_engine.active_locks

