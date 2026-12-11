
from database.connection import get_connection


def create_inspection_table():

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS solar_inspections (

                inspection_id SERIAL PRIMARY KEY,

                project_id INTEGER NOT NULL,

                installation_id INTEGER NOT NULL,

                inspection_date DATE NOT NULL,

                inspector_name VARCHAR(150) NOT NULL,

                inspection_type VARCHAR(50) NOT NULL
                    CHECK (
                        inspection_type IN (
                            'Initial Inspection',
                            'Progress Inspection',
                            'Safety Inspection',
                            'Final Inspection'
                        )
                    ),

                safety_check VARCHAR(30) NOT NULL
                    CHECK (
                        safety_check IN (
                            'Passed',
                            'Failed',
                            'Needs Review'
                        )
                    ),

                equipment_check VARCHAR(30) NOT NULL
                    CHECK (
                        equipment_check IN (
                            'Passed',
                            'Failed',
                            'Needs Review'
                        )
                    ),

                structural_check VARCHAR(30) NOT NULL
                    CHECK (
                        structural_check IN (
                            'Passed',
                            'Failed',
                            'Needs Review'
                        )
                    ),

                inspection_result VARCHAR(30) NOT NULL
                    CHECK (
                        inspection_result IN (
                            'Passed',
                            'Failed',
                            'Needs Review'
                        )
                    ),

                inspection_remarks TEXT,

                corrective_actions TEXT,

                next_inspection_date DATE,

                recorded_at TIMESTAMP NOT NULL
                    DEFAULT CURRENT_TIMESTAMP,

                CONSTRAINT fk_inspection_project
                    FOREIGN KEY (project_id)
                    REFERENCES solar_projects(project_id)
                    ON DELETE CASCADE,

                CONSTRAINT fk_inspection_installation
                    FOREIGN KEY (installation_id)
                    REFERENCES solar_installations(installation_id)
                    ON DELETE CASCADE,

                CONSTRAINT chk_next_inspection_date
                    CHECK (
                        next_inspection_date IS NULL
                        OR next_inspection_date >= inspection_date
                    )
            );
        """)

        connection.commit()

        print("-----------------------------------")
        print("SOLAR INSPECTION TABLE CREATED!")
        print("-----------------------------------")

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

    create_inspection_table()
