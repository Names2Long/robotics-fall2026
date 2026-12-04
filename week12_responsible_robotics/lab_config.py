from dataclasses import dataclass


@dataclass(frozen=True)
class LabConfig:
    title: str = "Lab 11 · Implementing and Justifying Responsible Robotics"
    submission_directory: str = "student_submission"


LAB = LabConfig()
