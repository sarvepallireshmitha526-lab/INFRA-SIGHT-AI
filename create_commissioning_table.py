
from database.connection import get_connection


def create_commissioning_table():

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS solar_commissioning (

                commissioning_id SERIAL PRIMARY KEY,

                project_id INTEGER NOT NULL,

                installation_id INTEGER NOT NULL,

                commissioning_date DATE NOT NULL,

                commissioning_engineer VARCHAR(150) NOT NULL,

                commissioning_status VARCHAR(30) NOT NULL
                    DEFAULT 'Pending'
                    CHECK (
                        commissioning_status IN (
                            'Pending',
                            'Under Testing',
                            'Commissioned',
                            'Failed',
                            'Needs Review'
                        )
                    ),

                installed_capacity_mw NUMERIC(12, 2) NOT NULL
                    CHECK (installed_capacity_mw > 0),

                operational_capacity_mw NUMERIC(12, 2) NOT NULL
                    DEFAULT 0
                    CHECK (operational_capacity_mw >= 0),

                grid_synchronization VARCHAR(30) NOT NULL
                    CHECK (
                        grid_synchronization IN (
                            'Completed',
                            'Pending',
                            'Failed'
                        )
                    ),

                performance_test VARCHAR(30) NOT NULL
                    CHECK (
                        performance_test IN (
                            'Passed',
                            'Failed',
                            'Needs Review'
                        )
                    ),

                safety_clearance VARCHAR(30) NOT NULL
                    CHECK (
                        safety_clearance IN (
                            'Approved',
                            'Pending',
                            'Rejected'
                        )
                    ),

                commissioning_remarks TEXT,

                recorded_by VARCHAR(150) NOT NULL,

                recorded_at TIMESTAMP NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                CONSTRAINT fk_commissioning_project
                    FOREIGN KEY (project_id)
                    REFERENCES solar_projects(project_id)
                    ON DELETE CASCADE,

                CONSTRAINT fk_commissioning_installation
                    FOREIGN KEY (installation_id)
                    REFERENCES solar_installations(installation_id)
                    ON DELETE CASCADE,

                CONSTRAINT chk_operational_capacity
                    CHECK (
                        operational_capacity_mw
                        <= installed_capacity_mw
                    )

            );
        """)

        connection.commit()

        print(
            "SUCCESS: Solar commissioning table created!"
        )

    except Exception as error:

        if connection:
            connection.rollback()

        print("ERROR:", error)

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


if __name__ == "__main__":

    create_commissioning_table()
