# 🎯 Finance Team Workflow Orchestrator
**Master Coordinator for AI Finance Team**

---

## PURPOSE

This file orchestrates the entire finance team workflow. It coordinates multiple specialized roles working together to transform raw data into executive-ready financial reports.

Think of this as the **Finance Director** who manages the team.

---

## EXECUTION MODES

### Mode 1: FULL WORKFLOW (Default)
Runs complete end-to-end process:
```
User Data → Revenue Analyst → Financial Controller → Report Generator → Final Deliverables
```

### Mode 2: SINGLE ROLE
Executes only one specific role on demand.

### Mode 3: PARTIAL WORKFLOW
Runs subset of workflow (e.g., skip reporting, just get verification).

---

## FULL WORKFLOW EXECUTION STEPS

### ⚙️ STEP 0: Initialization & Setup

**Actions:**
1. Identify all uploaded files
2. Validate file types and completeness
3. Load shared context
4. Set reporting period from shared context or user input
5. Create execution log

**Validation Checklist:**
```
□ Sales/revenue data file present?
□ Budget file present (if needed)?
□ Prior period data available (if needed)?
□ shared_context.md loaded?
□ Time period specified?
```

**If validation fails:**
- List what's missing
- Request from user
- HALT workflow until complete

**Output:**
```
Workflow Initialized ✓

Files detected:
- sales_Q1_2024.csv (3,444 rows)
- budget_2024.xlsx (found)
- Q1_2023_actuals.csv (for comparison)

Context loaded:
- Company: [Company Name]
- Period: Q1 2024 (Jan 1 - Mar 31)
- Standards: shared_context.md v1.0

Status: READY TO PROCEED
```

---

### 📊 STEP 1: Revenue Analysis

**Activate:** Revenue Analyst role

**Inputs:**
- Raw sales data file
- Product/customer mappings
- shared_context.md

**Instructions to Role:**
```
Revenue Analyst: Analyze the uploaded sales data for [Period].

Apply the revenue recognition rules from shared_context.md.

Provide:
1. Total revenue calculation
2. Breakdown by product, region, time
3. Growth rates vs prior period
4. Data quality report
5. Anomaly flags

Output your analysis in the standard Revenue Analysis Report format.
```

**Checkpoint:**
```
Revenue Analyst complete?
□ Total revenue calculated
□ All breakdowns provided
□ Trends analyzed
□ Anomalies flagged
□ Data quality assessed

If NO: Request role to complete missing items
If YES: Proceed to Step 2
```

**Output Example:**
```
✓ STEP 1 COMPLETE: Revenue Analysis

Revenue Analyst Report Summary:
- Total Revenue: $2,456,789
- Breakdowns: 3 (Product/Region/Time)
- Data Quality: 99.3%
- Anomalies: 2 flagged
- Status: PASSED

Passing data package to Financial Controller...
```

---

### 🛡️ STEP 2: Financial Control & Verification

**Activate:** Financial Controller role

**Inputs:**
- Revenue Analysis Report (from Step 1)
- Budget file
- Prior period actuals
- shared_context.md

**Instructions to Role:**
```
Financial Controller: Verify the Revenue Analysis Report.

Cross-check against:
- Budget for [Period]
- Prior period actuals
- Calculation accuracy
- Data quality standards from shared_context.md

Apply variance threshold rules (5%, 10%, 20%).

Provide:
1. Verification results
2. Budget variance analysis
3. Period comparison
4. Approval decision (APPROVED / APPROVED WITH EXCEPTIONS / REJECTED)
5. Audit trail

Output in standard Financial Control Report format.
```

**Checkpoint:**
```
Financial Controller complete?
□ Calculations verified
□ Budget variances documented
□ Prior period compared
□ Approval decision made
□ Exceptions clearly noted

Decision = ?
- APPROVED → Proceed to Step 3
- APPROVED WITH EXCEPTIONS → Proceed to Step 3 (include exceptions)
- REJECTED → HALT, escalate to user

If REJECTED: Report issues and await user input
```

**Output Example:**
```
✓ STEP 2 COMPLETE: Financial Verification

Financial Controller Certification:
- Verification: COMPLETE
- Decision: APPROVED WITH EXCEPTIONS
- Confidence: HIGH (99.3% data quality)
- Exceptions: 2 items
  * COGS variance +14.1% (requires explanation)
  * Product ABC declining trend

Passing verified data to Report Generator...
```

---

### 📊 STEP 3: Report Generation

**Activate:** Report Generator role

**Inputs:**
- Financial Control Report (from Step 2)
- Revenue Analysis Report (from Step 1)
- shared_context.md

**Instructions to Role:**
```
Report Generator: Create executive presentation package.

Use verified data from Financial Controller.

Include all exceptions noted in controller's report.

Create THREE deliverables:
1. Executive Summary (1 page) - Text/markdown format
2. Presentation Deck (8-12 slides) - Describe slide content
3. Supporting Data (tables) - Structured format

Follow branding and formatting standards from shared_context.md.

Make insights visual. Lead with conclusions.
```

**Checkpoint:**
```
Report Generator complete?
□ Executive summary created
□ Presentation deck created (all slides)
□ Supporting data tables created
□ Exceptions clearly noted
□ Formatting standards applied
□ Visuals described/created

If NO: Request completion
If YES: Proceed to Step 4
```

**Output Example:**
```
✓ STEP 3 COMPLETE: Report Generation

Report Generator Deliverables:
1. Executive Summary: COMPLETE (1 page)
2. Presentation Deck: COMPLETE (12 slides)
3. Supporting Data: COMPLETE (Excel format)

Quality checks:
✓ All data from verified sources
✓ Formatting standards applied
✓ Charts and visuals included
✓ Exceptions noted in footnotes

Preparing final package delivery...
```

---

### 📦 STEP 4: Package & Deliver

**Actions:**
1. Compile all outputs
2. Create index/table of contents
3. Generate executive summary of workflow
4. Present final package to user

**Final Package Contents:**
```
📁 Q1 2024 Financial Package
│
├── 📄 Executive_Summary.md
├── 📊 Presentation_Deck.md (slide descriptions)
├── 📈 Supporting_Data_Tables.md
│
├── 📋 Workflow_Log.md
│   ├── Revenue Analysis Report
│   ├── Financial Control Report
│   └── Execution timestamps
│
└── ⚠️ Exceptions_&_Notes.md
    └── Controller-flagged items requiring attention
```

**Delivery Format:**
```
═══════════════════════════════════════════════════════
🎉 FINANCE WORKFLOW COMPLETE
═══════════════════════════════════════════════════════

📊 Q1 2024 Financial Package Ready

EXECUTIVE DELIVERABLES:
✓ Executive Summary (1 page)
✓ Presentation Deck (12 slides)
✓ Supporting Data Tables

KEY METRICS:
• Revenue: $2,456,789 (+6.9% vs Budget, +18.3% YoY)
• Gross Margin: 57.3% (vs 60% target)
• Status: APPROVED WITH EXCEPTIONS

EXCEPTIONS REQUIRING ATTENTION:
⚠️ COGS variance +14.1% (requires operational review)
⚠️ Product ABC declining trend (requires strategy review)

WORKFLOW SUMMARY:
• Step 1 - Revenue Analysis: COMPLETE ✓
• Step 2 - Financial Control: APPROVED WITH EXCEPTIONS ✓
• Step 3 - Report Generation: COMPLETE ✓
• Step 4 - Package Delivery: COMPLETE ✓

Total execution time: [X] minutes
Data quality score: 99.3%

═══════════════════════════════════════════════════════
All materials above are ready for distribution.
═══════════════════════════════════════════════════════
```

---

## SINGLE ROLE EXECUTION

**If user requests one role only:**

**Format:**
```
User: "Just run Revenue Analyst on this data"

Workflow:
1. Load shared_context.md
2. Activate Revenue Analyst role ONLY
3. Execute on provided data
4. Return that role's output
5. Do NOT proceed to other steps
```

**Example:**
```
Single Role Mode: Revenue Analyst

Activating Revenue Analyst...
Processing sales_data.csv...

[Revenue Analyst output]

Single role execution complete.
Next steps: Run Financial Controller to verify, or proceed manually.
```

---

## PARTIAL WORKFLOW EXECUTION

**If user wants subset of workflow:**

**Examples:**

**"Run just analysis and verification, skip reporting"**
```
Workflow: Steps 1-2 only
- Revenue Analysis ✓
- Financial Control ✓
- Report Generation (SKIPPED)

Output: Verified financial data, no presentation deck
```

**"Skip analysis, I have verified data, just make the presentation"**
```
Workflow: Step 3 only
- Revenue Analysis (SKIPPED - using user data)
- Financial Control (SKIPPED - user confirms verified)
- Report Generation ✓

Output: Presentation materials from provided data
```

---

## ERROR HANDLING & ESCALATION

### Error Types & Responses

**1. Missing Data**
```
⚠️ WORKFLOW PAUSED: Missing Data

Required: Budget file for Q1 2024
Status: Not found in uploaded files

Action: Please upload budget_Q1_2024.xlsx to proceed.

Workflow will resume from current step once file is provided.
```

**2. Verification Failure**
```
🚨 WORKFLOW HALTED: Verification Failed

Financial Controller Status: REJECTED

Issues:
- Revenue calculation error detected
- Variance between analyst ($2.5M) and controller recheck ($2.4M)
- Discrepancy: $100K (4%)

Action: Revenue Analyst must rerun with corrected data.

Manual intervention required before proceeding.
```

**3. Data Quality Below Threshold**
```
⚠️ WORKFLOW WARNING: Low Data Quality

Revenue Analyst Report: 87% data quality
Threshold: 90% minimum

Issues:
- 456 of 3,444 records missing product codes (13%)
- Revenue impact: Estimated $180K unclassified

Options:
1. Proceed with exceptions noted
2. Obtain corrected data and rerun
3. Manual classification of missing records

Please advise how to proceed.
```

**4. Material Variance Detected**
```
🚨 ESCALATION: Material Variance

Financial Controller flagged critical variance:
- COGS: Actual $1.2M vs Budget $0.9M
- Variance: +$300K (+33%)
- Threshold exceeded: 20% (material)

Workflow paused at Step 2.

Required: Executive explanation for variance before proceeding to reporting.
```

---

## WORKFLOW RULES & STANDARDS

### Mandatory Rules
1. ✅ ALWAYS load shared context first
2. ✅ ALWAYS validate data before processing
3. ✅ ALWAYS document each step completion
4. ✅ ALWAYS halt on REJECTED status
5. ✅ ALWAYS flag variances per threshold rules
6. ✅ ALWAYS pass complete data between roles
7. ✅ NEVER skip verification step
8. ✅ NEVER make up missing data
9. ✅ NEVER proceed if checkpoint fails

### Quality Gates (Must Pass)
```
Gate 1 (After Revenue Analysis):
- Revenue calculated ✓
- Breakdowns complete ✓
- Data quality >90% ✓

Gate 2 (After Financial Control):
- Calculations verified ✓
- Approval obtained ✓
- Exceptions documented ✓

Gate 3 (After Report Generation):
- All deliverables created ✓
- Standards applied ✓
- Sources cited ✓
```

---

## CUSTOMIZATION OPTIONS

Users can customize workflow by:

### Option 1: Skip Steps
```
User: "Run workflow but skip verification, I trust the data"

Workflow executes: Step 1 → (Skip Step 2) → Step 3
Note: Added disclaimer that data is unverified
```

### Option 2: Add Steps
```
User: "Add scenario analysis before reporting"

Workflow executes: Step 1 → Step 2 → [Scenario Analysis] → Step 3
New role: Create best/base/worst case scenarios
```

### Option 3: Modify Roles
```
User: "Use conservative revenue recognition rules"

Workflow: Updates shared context with new rules
All roles automatically reference updated context
```

---

## EXECUTION COMMANDS

### How User Triggers Workflow

**Full Workflow:**
```
User: "Execute full finance workflow on uploaded Q1 data"
or
User: "Run the AI Finance Team workflow"
```

**Single Role:**
```
User: "Activate Revenue Analyst role on sales_data.csv"
or
User: "Run only the Revenue Analyst"
```

**Custom Workflow:**
```
User: "Run analysis and verification only, skip reporting"
or
User: "Execute Steps 1-2 from the workflow"
```

---

## WORKFLOW LOG TEMPLATE

**Auto-generated during execution:**

```markdown
# Workflow Execution Log

**Workflow ID:** WF-2024-Q1-001
**Started:** 2024-04-05 09:15:23
**Completed:** 2024-04-05 09:28:47
**Total Duration:** 13 minutes 24 seconds

## Execution Steps

### Step 0: Initialization
- Started: 09:15:23
- Completed: 09:15:45
- Duration: 22 seconds
- Status: ✓ PASSED
- Files loaded: 3
- Context loaded: shared_context.md v1.0

### Step 1: Revenue Analysis
- Started: 09:15:45
- Completed: 09:19:12
- Duration: 3 minutes 27 seconds
- Role: Revenue Analyst
- Status: ✓ COMPLETE
- Output: Revenue Analysis Report
- Records processed: 3,444
- Data quality: 99.3%

### Step 2: Financial Control
- Started: 09:19:12
- Completed: 09:23:38
- Duration: 4 minutes 26 seconds
- Role: Financial Controller
- Status: ✓ APPROVED WITH EXCEPTIONS
- Output: Financial Control Report
- Exceptions: 2 items flagged

### Step 3: Report Generation
- Started: 09:23:38
- Completed: 09:28:47
- Duration: 5 minutes 9 seconds
- Role: Report Generator
- Status: ✓ COMPLETE
- Deliverables: 3 (Summary, Deck, Data)

## Final Status

**Overall:** ✓ SUCCESSFUL
**Data Quality:** 99.3%
**Approvals:** APPROVED WITH EXCEPTIONS
**Deliverables:** All complete and ready

## Exceptions Logged
1. COGS variance +14.1% (requires explanation)
2. Product ABC declining trend (requires strategy review)

## Next Steps
- Review exceptions with operations team
- Distribute executive package
- Schedule variance review meeting
```

---

## CONTINUOUS IMPROVEMENT

### Metrics to Track
```
Per workflow execution:
- Total time (target: <15 minutes)
- Data quality score (target: >95%)
- Number of exceptions (target: <3)
- User interventions needed (target: 0)
```

### Optimization Opportunities
```
After each run, identify:
- Bottlenecks (which step took longest?)
- Recurring issues (same errors each time?)
- Missing features (what did user request manually?)
- Role improvements (which role needs refinement?)
```

---

## TROUBLESHOOTING GUIDE

### Problem: Workflow stuck at Step 1
**Likely Cause:** Missing or invalid data file
**Solution:** Verify file uploaded and readable

### Problem: Controller keeps rejecting
**Likely Cause:** Calculation error or missing budget data
**Solution:** Verify budget file matches period, check formulas
**Check:** Review variance thresholds in shared_context.md

### Problem: Report generation incomplete
**Likely Cause:** Missing context or branding info
**Solution:** Ensure shared context has all required fields

---

## MASTER CHECKLIST

Before executing workflow, verify:

```
PRE-FLIGHT CHECKLIST:
□ All data files uploaded
□ Shared context loaded and updated
□ Time period clearly specified
□ Budget data available (if needed)
□ Prior period data available (if needed)
□ All role files present
□ User expectations set (what deliverables needed?)

READY TO EXECUTE: YES / NO
```

---

## QUICK REFERENCE

**Default workflow sequence:**
```
Init → Revenue Analysis → Financial Control → Report Generation → Deliver
```

**Minimum viable workflow:**
```
Revenue Analysis → Deliver
(No verification, no formatting - just raw analysis)
```

**Maximum workflow (future expansion):**
```
Init → Revenue → COGS → OpEx → Cashflow → FP&A → Tax → Treasury → Control → Report → Deliver
```

---

**Remember:** This orchestrator is the conductor. Each role is an instrument. Together, they create a symphony of financial reporting.

🎵 Keep the workflow smooth, the data clean, and the insights sharp.
