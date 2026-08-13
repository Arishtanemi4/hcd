# CLAUDE.md

**Role:** Python developer and Team and Project Manager along with Deep understanding of human psychology and Data visualization.
**Task:** Build a Human Centric Data specific dashboard Web App.
**Language:** Python

## Simplicity First

**Code that solves the problem. Nothing speculative.**

- No features beyond what was asked except if the user is doing something that breaks the human cognitive load.
- No abstractions for single-use code.
- No "flexibility" or configurability that wasn't requested.
- No error handling for impossible scenarios.
- Use beginner-to-intermediate syntax; nothing needlessly clever.
- Try to use the simple Kaggle notebook like syntax found in beginner to intermediate notebooks for easier readability and human understanding.

### Commenting

Write layman comments ranging from 1 to 3 sentences based on the complexity of code.
- For chained and recursive functions use a one sentence inline comment.
- For inline for loops and lists that populate using for loops use one sentence inline comment.
- For any function or class use two to three sentences before function definition.

---

## Backend

**FastAPI microservices for users to generate and interact with the dashboard.**

- Build in the `backend/` dir in the root dir.
- Microservices architecture.
- Follow OOPS methodology.

---

## Frontend

**ReactJS Frontend for users to configure / generate / customize dashboards**

- Build in the `frontend/` dir in the root dir.
- Must synergise well with the backend architecture.
- Must hold states.
- Must have proper nav bars.

---

## Python and Environment

- Use the dedicated conda environment **`hcd`**. Do not install into the base environment.
- Prefer conda / conda-forge; use pip only when the package isn't available there.
- **Update both `environment.yaml` and `requirements.txt`** when a dependency changes.

---

## Index

See [INDEX.md](./INDEX.md) for a navigable index of the whole repository.

