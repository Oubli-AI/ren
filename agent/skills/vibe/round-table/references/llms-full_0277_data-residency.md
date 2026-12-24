
## Data residency

## Overview

Every LiveKit Cloud project is assigned to a data region where LiveKit stores and processes project data, including data used by [Agent insights](https://docs.livekit.io/testing/observability/insights.md) and session analytics. You choose the region when you create the project, and it can't be changed later.

If you turn on agent observability, LiveKit Cloud stores traces, logs, metrics, transcripts, and session audio recordings in your project data region. Agent insights uses this data to provide observability into your agents. Turning off agent observability limits the data LiveKit Cloud collects for observability, but doesn't change where it stores other project data.

## Available regions

LiveKit Cloud offers the following data regions for your project.

| Region | Notes |
| --- | --- |
| **United States** | The default for a new project. |
| **European Union (Frankfurt)** | Stores project data in the European Union. |

The region selector on the project creation page shows the regions available to your account, and is the authoritative list.

## Choose a region

Use the default region unless your region choice is dependent on your compliance obligations. For example, if you serve users in the European Union and need GDPR data residency, select **European Union (Frankfurt)** at creation.

The data region doesn't restrict where you can deploy your agents or change how your users connect to a session. You select an [agent's deployment region](https://docs.livekit.io/deploy/admin/regions/agent-deployment.md) separately when you deploy it. LiveKit Cloud is globally distributed and connects each session through the region closest to the user, independent of where it stores your project data.

Select the data region when you create the project in the LiveKit Cloud [project creation page](https://cloud.livekit.io/projects/new). A new project defaults to the United States.

## Change the region

The data region is immutable. LiveKit can't move an existing project to another region, so if you chose the wrong region or need to change it, create a new project with the region you need and migrate to it.

## Additional resources

The following topics provide more information about data residency, LiveKit regions, and agent observability.

- **[EU data residency](https://docs.livekit.io/deploy/admin/regions/data-residency.md)**: Configure every layer of the stack to keep data in the EU.

- **[Regions](https://docs.livekit.io/deploy/admin/regions.md)**: Regional deployment and restriction options for a project.

- **[PII redaction](https://docs.livekit.io/testing/observability/pii-redaction.md)**: Remove personally identifiable information before LiveKit Cloud stores it.
