import uuid

import streamlit as st
from sqlalchemy import select

from db import initialize_profile_tables
from fetch_jobs import SessionLocal
from models import (
    ProfileEducation,
    ProfileExperience,
    ProfileProject,
    ProfileSkill,
)


def get_records(model):
    with SessionLocal() as session:
        return session.scalars(
            select(model).order_by(model.created_at.desc())
        ).all()


def save_record(model, record_id, values):
    with SessionLocal() as session:
        record = (
            session.get(model, uuid.UUID(record_id))
            if record_id
            else model()
        )
        if record is None:
            raise LookupError("The selected profile entry no longer exists.")
        for field, value in values.items():
            setattr(record, field, value)
        session.add(record)
        session.commit()


def delete_record(model, record_id):
    with SessionLocal() as session:
        record = session.get(model, uuid.UUID(record_id))
        if record is None:
            raise LookupError("The selected profile entry no longer exists.")
        session.delete(record)
        session.commit()


def select_record(records, label, name_for, key):
    records_by_id = {str(record.id): record for record in records}
    options = ["new"] + list(records_by_id)
    selected_id = st.selectbox(
        label,
        options,
        format_func=lambda value: (
            "Add new" if value == "new" else name_for(records_by_id[value])
        ),
        key=key,
    )
    if selected_id == "new":
        return None
    return records_by_id[selected_id]


def date_fields(key, record=None, is_experience=False):
    currently_working = False
    if is_experience:
        currently_working = st.checkbox(
            "I currently work here",
            value=bool(record and record.currently_working),
            key=f"{key}_currently_working",
        )

    start_col, end_col = st.columns(2)
    start_date = start_col.date_input(
        "Start date",
        value=record.start_date if record else None,
        key=f"{key}_start_date",
    )
    end_date = end_col.date_input(
        "End date",
        value=record.end_date if record and not currently_working else None,
        disabled=currently_working,
        key=f"{key}_end_date",
    )
    return start_date, end_date, currently_working


def dates_are_valid(start_date, end_date):
    if start_date and end_date and end_date < start_date:
        st.error("End date must be on or after the start date.")
        return False
    return True


def display_rows(rows):
    if rows:
        st.dataframe(rows, use_container_width=True, hide_index=True)
    else:
        st.info("No entries yet.")


initialize_profile_tables()

st.set_page_config(page_title="Career Profile", layout="wide")
st.title("Career Profile Dashboard")
st.caption("Add and maintain the profile information used for your job search.")

projects = get_records(ProfileProject)
skills = get_records(ProfileSkill)
education_entries = get_records(ProfileEducation)
experience_entries = get_records(ProfileExperience)

metric_cols = st.columns(4)
metric_cols[0].metric("Projects", len(projects))
metric_cols[1].metric("Skills", len(skills))
metric_cols[2].metric("Education", len(education_entries))
metric_cols[3].metric("Experience", len(experience_entries))

projects_tab, skills_tab, education_tab, experience_tab = st.tabs(
    ["Projects", "Skills", "Education", "Experience"]
)

with projects_tab:
    project = select_record(
        projects,
        "Choose a project to edit",
        lambda item: f"{item.name} ({str(item.id)[:8]})",
        "project_to_edit",
    )
    project_key = str(project.id) if project else "new"
    with st.form("project_form"):
        project_name = st.text_input(
            "Project name",
            value=project.name if project else "",
            key=f"project_name_{project_key}",
        )
        project_description = st.text_area(
            "Description",
            value=project.description if project else "",
            key=f"project_description_{project_key}",
        )
        technologies = st.text_input(
            "Technologies (comma-separated)",
            value=", ".join(project.technologies or []) if project else "",
            key=f"project_technologies_{project_key}",
        )
        project_url = st.text_input(
            "Project URL",
            value=project.url or "" if project else "",
            key=f"project_url_{project_key}",
        )
        project_start, project_end, _ = date_fields(
            f"project_{project_key}", project
        )
        submitted = st.form_submit_button(
            "Save project" if project else "Add project"
        )
        if submitted:
            if not project_name.strip():
                st.error("Project name is required.")
            elif dates_are_valid(project_start, project_end):
                save_record(
                    ProfileProject,
                    str(project.id) if project else None,
                    {
                        "name": project_name.strip(),
                        "description": project_description.strip(),
                        "technologies": [
                            value.strip()
                            for value in technologies.split(",")
                            if value.strip()
                        ],
                        "url": project_url.strip() or None,
                        "start_date": project_start,
                        "end_date": project_end,
                    },
                )
                st.success("Project saved.")
                st.rerun()
    if project and st.button("Delete project", key="delete_project"):
        delete_record(ProfileProject, str(project.id))
        st.rerun()
    display_rows(
        [
            {
                "Project": item.name,
                "Technologies": ", ".join(item.technologies or []),
                "URL": item.url or "",
                "Start": item.start_date,
                "End": item.end_date,
            }
            for item in projects
        ]
    )

with skills_tab:
    skill = select_record(
        skills,
        "Choose a skill to edit",
        lambda item: f"{item.name} ({str(item.id)[:8]})",
        "skill_to_edit",
    )
    skill_key = str(skill.id) if skill else "new"
    proficiency_options = ["Not specified", "Beginner", "Intermediate", "Advanced", "Expert"]
    current_proficiency = skill.proficiency if skill and skill.proficiency else "Not specified"
    proficiency_index = (
        proficiency_options.index(current_proficiency)
        if current_proficiency in proficiency_options
        else 0
    )
    with st.form("skill_form"):
        skill_name = st.text_input(
            "Skill name",
            value=skill.name if skill else "",
            key=f"skill_name_{skill_key}",
        )
        proficiency = st.selectbox(
            "Proficiency",
            proficiency_options,
            index=proficiency_index,
            key=f"skill_proficiency_{skill_key}",
        )
        years = st.number_input(
            "Years of experience",
            min_value=0,
            step=1,
            value=skill.years_experience or 0 if skill else 0,
            key=f"skill_years_{skill_key}",
        )
        submitted = st.form_submit_button("Save skill" if skill else "Add skill")
        if submitted:
            duplicate = any(
                item.name.casefold() == skill_name.strip().casefold()
                and (not skill or item.id != skill.id)
                for item in skills
            )
            if not skill_name.strip():
                st.error("Skill name is required.")
            elif duplicate:
                st.error("That skill is already in your profile.")
            else:
                save_record(
                    ProfileSkill,
                    str(skill.id) if skill else None,
                    {
                        "name": skill_name.strip(),
                        "proficiency": (
                            None if proficiency == "Not specified" else proficiency
                        ),
                        "years_experience": int(years) or None,
                    },
                )
                st.success("Skill saved.")
                st.rerun()
    if skill and st.button("Delete skill", key="delete_skill"):
        delete_record(ProfileSkill, str(skill.id))
        st.rerun()
    display_rows(
        [
            {
                "Skill": item.name,
                "Proficiency": item.proficiency or "",
                "Years of experience": item.years_experience or "",
            }
            for item in skills
        ]
    )

with education_tab:
    education = select_record(
        education_entries,
        "Choose an education entry to edit",
        lambda item: f"{item.institution} ({str(item.id)[:8]})",
        "education_to_edit",
    )
    education_key = str(education.id) if education else "new"
    with st.form("education_form"):
        institution = st.text_input(
            "Institution",
            value=education.institution if education else "",
            key=f"education_institution_{education_key}",
        )
        degree = st.text_input(
            "Degree",
            value=education.degree if education else "",
            key=f"education_degree_{education_key}",
        )
        field_of_study = st.text_input(
            "Field of study",
            value=education.field_of_study if education else "",
            key=f"education_field_{education_key}",
        )
        description = st.text_area(
            "Additional details",
            value=education.description if education else "",
            key=f"education_description_{education_key}",
        )
        education_start, education_end, _ = date_fields(
            f"education_{education_key}", education
        )
        submitted = st.form_submit_button(
            "Save education" if education else "Add education"
        )
        if submitted:
            if not institution.strip():
                st.error("Institution is required.")
            elif dates_are_valid(education_start, education_end):
                save_record(
                    ProfileEducation,
                    str(education.id) if education else None,
                    {
                        "institution": institution.strip(),
                        "degree": degree.strip(),
                        "field_of_study": field_of_study.strip(),
                        "description": description.strip(),
                        "start_date": education_start,
                        "end_date": education_end,
                    },
                )
                st.success("Education entry saved.")
                st.rerun()
    if education and st.button("Delete education", key="delete_education"):
        delete_record(ProfileEducation, str(education.id))
        st.rerun()
    display_rows(
        [
            {
                "Institution": item.institution,
                "Degree": item.degree,
                "Field of study": item.field_of_study,
                "Start": item.start_date,
                "End": item.end_date,
            }
            for item in education_entries
        ]
    )

with experience_tab:
    experience = select_record(
        experience_entries,
        "Choose an experience entry to edit",
        lambda item: f"{item.title} at {item.company} ({str(item.id)[:8]})",
        "experience_to_edit",
    )
    experience_key = str(experience.id) if experience else "new"
    with st.form("experience_form"):
        job_title = st.text_input(
            "Job title",
            value=experience.title if experience else "",
            key=f"experience_title_{experience_key}",
        )
        company = st.text_input(
            "Company",
            value=experience.company if experience else "",
            key=f"experience_company_{experience_key}",
        )
        location = st.text_input(
            "Location",
            value=experience.location if experience else "",
            key=f"experience_location_{experience_key}",
        )
        description = st.text_area(
            "Responsibilities and achievements",
            value=experience.description if experience else "",
            key=f"experience_description_{experience_key}",
        )
        experience_start, experience_end, currently_working = date_fields(
            f"experience_{experience_key}", experience, is_experience=True
        )
        submitted = st.form_submit_button(
            "Save experience" if experience else "Add experience"
        )
        if submitted:
            if not job_title.strip() or not company.strip():
                st.error("Job title and company are required.")
            elif dates_are_valid(experience_start, experience_end):
                save_record(
                    ProfileExperience,
                    str(experience.id) if experience else None,
                    {
                        "title": job_title.strip(),
                        "company": company.strip(),
                        "location": location.strip(),
                        "description": description.strip(),
                        "start_date": experience_start,
                        "end_date": experience_end,
                        "currently_working": currently_working,
                    },
                )
                st.success("Experience entry saved.")
                st.rerun()
    if experience and st.button("Delete experience", key="delete_experience"):
        delete_record(ProfileExperience, str(experience.id))
        st.rerun()
    display_rows(
        [
            {
                "Job title": item.title,
                "Company": item.company,
                "Location": item.location,
                "Current": "Yes" if item.currently_working else "No",
                "Start": item.start_date,
                "End": item.end_date,
            }
            for item in experience_entries
        ]
    )
