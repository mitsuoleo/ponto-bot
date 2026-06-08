from app.domain.models.work_day import WorkDay


def test_work_day_has_unique_user_date_constraint():
    unique_columns = {
        tuple(column.name for column in constraint.columns)
        for constraint in WorkDay.__table__.constraints
        if constraint.__class__.__name__ == "UniqueConstraint"
    }

    assert ("user_id", "date") in unique_columns
