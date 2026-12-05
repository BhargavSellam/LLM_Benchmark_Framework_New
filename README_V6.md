V6: screenshot-based playground, two navigation destinations. Saved runs and exports are accessible from Analytics. Old history and experiment URLs redirect; batch worker and backend unchanged. Analytics uses local HTML meters and tables, no external chart CDN. API calls remain synchronous; this is not a timeout fix. Install requirements, copy .env.example to .env, configure keys, migrate, test, runserver. Browser and Django integration tests not run in build environment.

## Evaluation Details tab (updated)

The home-page navigation now includes **Evaluation Details**. After completing a Playground comparison, open this tab to review the latest successful model assessments from that browser session. Select a provider tab to view its overall quality score, the judge's overall evaluation feedback, and the six rubric scores with their criterion-specific explanations.

The page uses the existing `criterion_reasons` and `reason` fields returned by the LLM-as-a-Judge; it does not use fixed/sample feedback. A comparison must be run first. The latest report is stored in the Django session and is available while navigating between tabs in the same browser session.

The update package intentionally excludes `.env` and the bundled virtual environment. Copy `.env.example` to `.env` and configure your own provider credentials before running the application.
