def test_create_add_list_and_persist(db):
    from project_tools import create_project, add_task, list_tasks

    pid = create_project("Test", deadline="2027-01-01")["project_id"]
    task = add_task(pid, "Write script", priority="high")
    assert task["priority"] == "high"
    result = list_tasks(pid)
    assert result["count"] == 1
    assert result["tasks"][0]["title"] == "Write script"
    assert "error" in add_task(pid + 100, "Missing")
    assert "error" in list_tasks(pid + 100)
    assert add_task(pid, "Fallback", priority="invalid")["priority"] == "medium"
