def test_public_python_api_exports_lifecycle_types():
    from chatsync import (
        ChatSyncService,
        Endpoint,
        SyncPlan,
        SyncRun,
        VerificationReport,
    )

    assert ChatSyncService.__name__ == "ChatSyncService"
    assert Endpoint.__name__ == "Endpoint"
    assert SyncPlan.__name__ == "SyncPlan"
    assert SyncRun.__name__ == "SyncRun"
    assert VerificationReport.__name__ == "VerificationReport"
