
from database.connection import get_connection


def create_maintenance_table():
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS solar_maintenance (
                maintenance_id SERIAL PRIMARY KEY,

                project_id INTEGER NOT NULL,
                installation_id INTEGER NOT NULL,

                maintenance_type VARCHAR(50) NOT NULL
                    CHECK (maintenance_type IN (
                        'Preventive',
                        'Corrective',
                        'Emergency',
                        'Routine'
                    )),

                maintenance_date DATE NOT NULL,
                next_maintenance_date DATE,

                issue_description TEXT,
                maintenance_actions TEXT,

                technician_name VARCHAR(150) NOT NULL,
                maintenance_cost NUMERIC(12, 2) NOT NULL DEFAULT 0
                    CHECK (maintenance_cost >= 0),

                maintenance_status VARCHAR(30) NOT NULL DEFAULT 'Scheduled'
                    CHECK (maintenance_status IN (
                        'Scheduled',
                        'In Progress',
                        'Completed',
                        'On Hold'
                    )),

                performance_observation TEXT,
                recorded_by VARCHAR(150) NOT NULL,

                recorded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

                CONSTRAINT fk_maintenance_project
                    FOREIGN KEY (project_id)
                    REFERENCES solar_projects(project_id)
                    ON DELETE CASCADE,

                CONSTRAINT fk_maintenance_installation
                    FOREIGN KEY (installation_id)
                    REFERENCES solar_installations(installation_id)
                    ON DELETE CASCADE,

                CONSTRAINT chk_next_maintenance_date
                    CHECK (
                        next_maintenance_date IS NULL
                        OR next_maintenance_date >= maintenance_date
                    )
            );
        """)

        connection.commit()
        print("Solar maintenance table created successfully!")

    except Exception as error:
        if connection:
            connection.rollback()
        print("Error creating maintenance table:", error)

    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()


if __name__ == "__main__":
    create_maintenance_table()
