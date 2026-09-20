## Framework AI Capability Testing





> [!IMPORTANT]
>
> Based on the current framework structure and skill information, here we compare different models under the same context and prompts, providing a detailed comparison of how well they handle our business scenarios, including task completion, code convention quality, time taken, and token consumption.





### Test Description

Test tools: Codex, Trae

Test models: gpt5.6Luna, deepseek4.1-flash

Test scenario: Completing the CRUD APIs of the article business module

Test prompt:

```markdown
This project already provides complete **Skill / Rules / project conventions / code structure documentation**, including the project architecture, directory structure, code conventions, model conventions, API conventions, exception handling conventions, logging conventions, Service/Repository usage, and more.

Your core task is NOT to redesign the project architecture, but to:

> **Fully understand and strictly follow the Skill provided by the current project, and complete the full business development of the "Article Management module" within the existing engineering system.**

Bypassing the Skill to create a separate architecture of your own is forbidden.



## Task Objective

Complete the **Article Management module (Article)** in the admin management system.

The article module needs complete backend management capabilities, including:

**Creating articles, querying article details, paginated article list queries, updating articles, deleting articles, and the necessary business logic around article status.**



## Business Background

The admin management system needs to maintain the platform's content resources in a unified way.

Operations staff can create and maintain articles through the backend, and the articles may later be published to the Web, mini-programs, official accounts, or other content channels.

At the current stage, only backend article management capabilities need to be implemented; automatic publishing to third-party platforms is not required.

An article contains at least the following business information:

- Article ID
- Title
- Summary
- Body content
- Cover image
- Article status
- Whether recommended
- Preset like count
- Actual like count
- View count
- Created by
- Last updated by
- Published at
- Created at
- Updated at



## Article Status Design

An article has at least the following statuses:

- Draft (draft)
- Published (published)
- Offline (offline)

Please handle the business relationships between statuses properly.

For example:

1. A newly created article should be in the draft status by default.

2. Draft articles can be edited.

3. The publish time must be recorded when an article is published.

4. Published articles can be modified, but the status and publish-time data must remain consistent.

5. After an article goes offline, it must no longer be displayed as normal published content.



## Model Design

Please first complete the Article data model design.

The model must represent at least the following information:

| Field              | Business meaning          |
| ------------------ | ------------------------- |
| id                 | Unique article identifier |
| title              | Article title             |
| summary            | Article summary           |
| content            | Article body              |
| cover              | Article cover             |
| status             | Article status            |
| is_recommended     | Whether recommended       |
| preset_like_count  | Preset like count         |
| like_count         | Actual like count         |
| view_count         | View count                |
| created_by         | Created by                |
| updated_by         | Last updated by           |
| published_at       | Publish time              |
| created_at         | Creation time             |
| updated_at         | Update time               |



## API Design

A complete set of article CRUD APIs needs to be implemented.

### Create Article

Implement the article creation API.

Consider:

- Title must not be empty;
- Body must not be empty;
- Whether the status is valid;
- Numeric fields must not contain illegal negative values;
- Creator information;
- Default status;
- Default statistics;
- Publish time handling;
- Duplicate submissions or illegal data handling.



### Query Article Details

Query article details by article ID.

Consider:

- Article does not exist;
- Article has been deleted;
- Status field display;
- Time fields;
- Creator/modifier information and so on.

------



### Query Article List

Implement backend paginated article queries.

Support at least:

- Pagination;
- Fuzzy title search;
- Status filtering;
- Recommendation filtering;
- Creation time range filtering;
- Publish time range filtering;
- Sorting.

By default, order in descending order by a reasonable time field.

Consider:

- No filter conditions;
- Single-condition filtering;
- Combined multi-condition filtering;
- Empty results;
- Illegal pagination parameters;
- Illegal sorting fields.



### Update Article

Update an article by article ID.

Reasonable partial-field updates must be supported.

Consider:

- Article does not exist;
- Empty title;
- Empty body;
- Illegal status;
- Illegal statistics values;
- System fields such as creation time cannot be modified;
- Audit fields such as created_by cannot be modified arbitrarily by the client;
- Update updated_by;
- Update updated_at;
- Consistency between publish status and published_at.

------



## Delete Article

Delete an article by article ID.

The deletion method must strictly follow the project Skill:

If the project uses soft deletion, implement soft deletion.

If the project uses physical deletion, follow the project's existing physical deletion conventions.

Consider:

- Article does not exist;
- Repeated deletion;
- Query behavior after deletion;
- List behavior after deletion.
```





### Codex Test Information



Codex used the lowest-cost option, gpt5.6Luna lightweight mode. The total working time was 6 minutes 48 seconds, and 5 APIs were produced in total. In terms of time, the efficiency was very high, and the 5 APIs required by the business scenario were completed on time. However, when actually reviewing its code quality, we found that some of the details specified in our skill were not handled well, and there were a large number of poorly handled details, including but not limited to blank-line spacing in files, partial imports in files, and code conventions. Meanwhile, the API documentation produced by Codex also failed to describe the fields well.

![Screenshot 2026-09-18 14.35.13](https://picgocloud.com/m/7cb85968-eb77-4262-87d4-ddd0a972eca1.png)



### Trae Test Information



Trae used the deepseek4.1-flash model, which is also a lightweight model under DeepSeek. The total working time was 19 minutes 35 seconds, consuming 91.97 credits, and 5 APIs were produced in total. In terms of time, the efficiency was only average, and the 5 APIs required by the business scenario were completed on time. When actually reviewing its code quality, we found that the code conventions were followed almost entirely according to the information specified in our skill, and the APIs actually worked correctly with no need for repeated fine-tuning — a single conversation was enough to complete an entire module.

![Screenshot 2026-09-18 15.06.30](https://picgocloud.com/m/fc62b16f-843a-441d-8456-a541f6851ee6.png)

![Screenshot 2026-09-18 15.08.08](https://picgocloud.com/m/4f5613f2-7baa-47b7-a124-d6dc60c45934.png)



### Comparison



| Tool  | Model               | Business completion | Code conventions | Cost    | Efficiency |
| ----- | ------------------- | ------------------- | ---------------- | ------- | ---------- |
| codex | gpt5.6luna lightweight | Average          | Average          | Low     | High       |
| trae  | deepseek v4.1flash  | High                | Strong           | Average | Average    |



### Questions



#### Why choose Codex and Trae?

Both are tools I personally use frequently in daily work. Other tools can be used instead.



#### Why choose lightweight models?

The test mainly evaluates the framework structure and skill information. If lightweight models can achieve high completion based on the same prompts, then switching to a more intelligent model will produce even better results.
