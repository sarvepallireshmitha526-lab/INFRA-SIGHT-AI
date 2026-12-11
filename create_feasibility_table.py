
from database.connection import get_connection


def create_feasibility_table():

    connection = None
    cursor = None

    try:

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS technical_assessments (

                assessment_id SERIAL PRIMARY KEY,

                project_id INTEGER NOT NULL,

                available_area_acres NUMERIC(12, 2),

                site_suitability VARCHAR(50),

                shading_level VARCHAR(30),

                site_condition VARCHAR(100),

                estimated_generation_mwh NUMERIC(12, 2),

                assessment_status VARCHAR(30)
                    NOT NULL DEFAULT 'Pending'
                    CHECK (
                        assessment_status IN (
                            'Pending',
                            'Feasible',
                            'Not Feasible',
                            'Needs Review'
                        )
                    ),

                assessment_remarks TEXT,

                assessor_name VARCHAR(150),

                assessed_at TIMESTAMP
                    NOT NULL DEFAULT CURRENT_TIMESTAMP,

                CONSTRAINT fk_assessment_project
                    FOREIGN KEY (project_id)
                    REFERENCES solar_projects(project_id)
                    ON DELETE CASCADE
            );
        """)

        connection.commit()

        print("Technical assessments table created successfully!")

    except Exception as error:

        if connection:
            connection.rollback()

        print("Error creating table:", error)

    finally:

        if cursor:
            cursor.close()

        if connection:
            connection.close()


if __name__ == "__main__":

    create_feasibility_table()
