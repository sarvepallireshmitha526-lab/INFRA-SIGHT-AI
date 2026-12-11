
from database.connection import get_connection


def create_installation_table():

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS solar_installations (

                installation_id SERIAL PRIMARY KEY,

                project_id INTEGER NOT NULL,

                contractor_name VARCHAR(200) NOT NULL,

                contractor_contact VARCHAR(100),

                installation_start_date DATE NOT NULL,

                expected_completion_date DATE,

                actual_completion_date DATE,

                installed_capacity_mw NUMERIC(12, 2)
                    NOT NULL DEFAULT 0
                    CHECK (installed_capacity_mw >= 0),

                progress_percentage NUMERIC(5, 2)
                    NOT NULL DEFAULT 0
                    CHECK (
                        progress_percentage >= 0
                        AND progress_percentage <= 100
                    ),

                equipment_details TEXT,

                installation_status VARCHAR(30)
                    NOT NULL DEFAULT 'Planning'
                    CHECK (
                        installation_status IN (
                            'Planning',
                            'In Progress',
                            'On Hold',
                            'Completed',
                            'Cancelled'
                        )
                    ),

                installation_remarks TEXT,

                recorded_by VARCHAR(150) NOT NULL,

                created_at TIMESTAMP
                    NOT NULL DEFAULT CURRENT_TIMESTAMP,

                updated_at TIMESTAMP
                    NOT NULL DEFAULT CURRENT_TIMESTAMP,

                CONSTRAINT fk_installation_project
                    FOREIGN KEY (project_id)
                    REFERENCES solar_projects(project_id)
                    ON DELETE CASCADE,

                CONSTRAINT chk_expected_date
                    CHECK (
                        expected_completion_date IS NULL
                        OR expected_completion_date >= installation_start_date
                    ),

                CONSTRAINT chk_actual_date
                    CHECK (
                        actual_completion_date IS NULL
                        OR actual_completion_date >= installation_start_date
                    )

            );
        """)

        connection.commit()

        print("Solar installation table created successfully!")

    except Exception:

        if connection:
            connection.rollback()

        raise

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


if __name__ == "__main__":

    create_installation_table()
