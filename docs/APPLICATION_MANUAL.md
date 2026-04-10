# HOA Manager Visual Operations Manual

## 1. About This Manual

This manual explains how to use the live HOA Manager dashboard in its current build.
It is written for superadmins, staff, approvers, office personnel, testers, and thesis readers.

This version is a visual operating guide.
Each major dashboard section includes:

- what the section is for
- the exact panel or card to use
- a step-by-step example
- a figure showing the expected output on screen

The screenshots use sample HOA data from the demo environment, so names, totals, and counts may differ in another deployment.

This manual is grouped into five major parts so the flow is easier to follow:

- `Part I. Orientation and Navigation`: what the app does, how the sections are grouped, and how users sign in.
- `Part II. Core Member, Financial, and RFID Operations`: the everyday office work for members, payments, standing, and RFID use.
- `Part III. Documents, Forms, and Approvals`: the work permit package, uploads, HOA form export, and approval flow.
- `Part IV. Reports, Administration, and Settings`: reporting, exports, admin-account tasks, and backups.
- `Part V. Workflows, Troubleshooting, and Reference`: end-to-end examples, fixes for common issues, and the RFID rationale.

## 2. What The Application Does

HOA Manager centralizes HOA office work that is usually split across paper forms, spreadsheets, and manual logs.

The dashboard includes:

- admin sign-in and role-based access
- member records
- monthly due schedule management and running member payment credits
- member standing monitoring, including `good standing`, `delinquent`, and `dormant`
- RFID-based card assignment, access logging, and meeting attendance
- document upload, HOA form generation, approvals, and permit delivery
- rental handling for parking, clubhouse, basketball court, tables, and chairs
- reports, exports, notifications, audit history, backups, and settings

The member record is the center of the system.
Finance, RFID, documents, rentals, and approvals all connect back to a member.

## 2A. Application Parts At A Glance

Use this quick guide when you want to understand what each major dashboard part is for before reading the detailed steps.

- `Dashboard`: shows the overall situation of the HOA, including key counts, charts, search, and notifications.
- `Members`: stores homeowner records, unit details, contact information, joined date, member category, and member-linked RFID data.
- `Financial`: handles due-rate changes, payment posting, member standing, transactions, payment plans, rentals, construction bond monitoring, cash turnover, and rental proceeds.
- `RFID`: handles card enrollment, attendance, reader checks, access logs, and incident review.
- `Documents`: stores uploaded files, generated HOA forms, permit-package tracking, release follow-up, work permit review, construction bond recording, and permit delivery.
- `Approvals`: is the decision area where pending documents are reviewed, approved, or rejected.
- `Reports`: shows charts, trend summaries, and export buttons for members, finance, rentals, security, cash turnover, and audit-style files.
- `Admin Center`: manages admin accounts, roles, admin RFID cards, and the audit trail.
- `Settings`: stores system preferences, notification options, backup settings, and backup files.

## 3. User Roles And Sign-In

The system uses three actual dashboard roles:

- `superadmin`
- `staff`
- `approver`

### What Each Role Can Do

- `superadmin`: full access to Dashboard, Members, Financial, RFID, Documents, Approvals, Reports, Admin Center, and Settings
- `staff`: operational access to Dashboard, Members, Financial, RFID, Documents, Approvals, Reports, and Settings
- `approver`: focused access to Dashboard, Documents, Approvals, and Settings

### How To Sign In

1. Open `/auth` in the browser.
2. Stay on the `Sign In` tab of the admin portal.
3. Type the assigned username in the username field.
4. Type the password in the password field.
5. Click `Sign In`.
6. Wait for the dashboard to redirect to `/dashboard`.

![Figure 1. Admin portal login and registration screen.](manual_assets/screenshots/01-auth-portal.png)

### Actual Sign-In Example

Use the actual sign-in panel below as the example flow.
The credentials shown here are fictitious and are only for illustration.

Example values:

- username: `staff.demo`
- password: `ExamplePass123`

Actual process:

1. Open `/auth`.
![Step 1 screenshot: open the sign-in page.](manual_assets/screenshots/01b-sign-in-step-1.png)
2. Enter the username in the `Username` textbox.
![Step 2 screenshot: enter the username.](manual_assets/screenshots/01c-sign-in-step-1.png)
3. Enter the password in the `Password` textbox.
![Step 3 screenshot: enter the password.](manual_assets/screenshots/01c-sign-in-step-2.png)
4. Click `Sign In`.
![Step 4 screenshot: click Sign In.](manual_assets/screenshots/01c-sign-in-step-3.png)

### Expected Output

- the dashboard opens
- `Members`, `Financial`, `RFID`, `Documents`, `Approvals`, and `Reports` appear in the left navigation
- `Admin Center` does not appear for staff

![Visual for the sign-in expected output.](manual_assets/screenshots/02b-dashboard-output.png)

## 4. Dashboard Home

The Dashboard section is the first overview screen.
Use it to see the current status of members, finance, approvals, and security before opening a detailed tab.

![Figure 2. Dashboard home with key summary cards and charts.](manual_assets/screenshots/02-dashboard-home.png)

### Dashboard Graph Meanings

- `Financial Overview`: compares the recent income side and expense side so staff can quickly see whether collections are staying ahead of spending.
- `Access Events Today`: shows the latest RFID access activity trend for the day so unusual spikes, quiet periods, or possible access issues are easier to notice.

![Figure 2A. Focused Financial Overview panel.](manual_assets/screenshots/02e-dashboard-financial-overview-focus.png)

![Figure 2B. Focused Access Events Today panel.](manual_assets/screenshots/02f-dashboard-access-events-focus.png)

How to read the dashboard charts:

- taller bars or lines usually mean more recorded activity for that period
- if finance drops while expenses stay high, collections may need follow-up
- if access activity suddenly rises or falls, review `RFID` for logs or incidents

### Main Parts

- top summary cards
- charts
- top bar search
- notification button

### What Each Part Means

- `Summary cards`: show the fastest status check for pending approvals, finance, members, and activity totals.
- `Charts`: turn recent records into a quick visual trend so staff can spot changes without opening each section.
- `Top bar search`: jumps directly to a member, document, approval, or financial record.
- `Notification button`: opens the latest reminders, status updates, and internal dashboard alerts.

![Figure 2C. Focused summary cards panel.](manual_assets/screenshots/02d-dashboard-summary-focus.png)

![Figure 2D. Focused alerts panel.](manual_assets/screenshots/02g-dashboard-alerts-focus.png)

### How To Use It

1. Open the `Dashboard` tab.
2. Review the summary cards first.
3. Use the charts to spot trends.
4. Use search when you need to jump directly to a member, document, approval, or financial record.

### Example

Example: `Liza Cruz`, a fictitious staff user, signs in at `8:30 AM` and wants to see whether there are urgent items before the HOA office starts normal processing

1. Open the dashboard.
![Step 1 screenshot: dashboard opens to the summary cards.](manual_assets/screenshots/02c-dashboard-review-step-1.png)
2. Check the `Pending Approvals` card first.
![Step 2 screenshot: review the pending approvals card.](manual_assets/screenshots/02c-dashboard-review-step-2.png)
3. Review the `Financial Overview` chart to see whether collections and expenses look normal.
![Step 3 screenshot: review the financial overview chart.](manual_assets/screenshots/02c-dashboard-review-step-3.png)
4. Check the alerts panel for reminders, warnings, or dashboard notices that need follow-up.
![Step 4 screenshot: review the alerts panel.](manual_assets/screenshots/02c-dashboard-review-step-4.png)

### Expected Output

- you immediately see current counts and totals
- clicking another section lets you investigate the item in detail
- search can jump you directly to the correct row or card without opening each section manually

![Figure 2E. Overall dashboard output after successful sign-in.](manual_assets/screenshots/02b-dashboard-output.png)

## 5. Members Section

Use the Members section to maintain homeowner records, contact information, unit numbers, and member-linked RFID cards.

![Figure 3. Members directory with search, export, and member actions.](manual_assets/screenshots/03-members-directory.png)

### What You Can Do

- add a member
- edit a member
- activate or deactivate a member
- assign or reassign a member RFID card
- export the member list

### What Each Part Means

- `Member directory`: the main list of all member records already saved in the system.
- `Add Member`: the form used to create a new homeowner record.
- `Edit Member`: updates the existing profile, address, email, or category of a saved record.
- `RFID assignment`: links a scanned UID to the selected member account.
- `Export`: downloads the current member list for reporting or printing.

### Add A New Member

1. Open `Members`.
2. Click `Add Member`.
3. Enter `First Name` and `Last Name`.
4. Enter `Email` if available.
5. Set `Joined Date` and `Member Category` when needed.
6. Enter `Street Address`, `Blk #`, and `Lot #`.
7. Confirm the generated `Unit Number`.
8. Enter the `Contact Number`.
9. Click `Add Member`.

![Figure 4. Add Member modal with the required core member fields.](manual_assets/screenshots/04-add-member-modal.png)

### Important Note

The member form no longer asks for a per-member monthly due.
Monthly due is now managed from the Financial section through the shared effective-date schedule.

The app also generates the unit number automatically from the address.

Unit format:

- short unit code: `NVD-{Blk#}-{Lot#}`
- full stored label: `Street Address Blk {Blk#} Lot {Lot#} UNIT: NVD-{Blk#}-{Lot#}`
- when block and lot are numeric, the app pads them for consistency

Example:

- `Bamboo Street`, `Blk 2`, `Lot 3`
- full unit label becomes `Bamboo Street Blk 2 Lot 3 UNIT: NVD-02-03`

### Example

Example: adding `Maria Santos` in `Bamboo Street Blk 2 Lot 3 UNIT: NVD-02-03`

1. Enter `Maria` and `Santos` in the name fields.
![Step 1 screenshot: start with the member name fields.](manual_assets/screenshots/04c-add-member-step-1.png)
2. Fill the profile details such as email, joined date, and member category.
![Step 2 screenshot: fill the profile details.](manual_assets/screenshots/04c-add-member-step-2.png)
3. Enter the address details for `Bamboo Street`, `Blk 2`, and `Lot 3`.
![Step 3 screenshot: fill the address fields.](manual_assets/screenshots/04c-add-member-step-3.png)
4. Review the generated unit `Bamboo Street Blk 2 Lot 3 UNIT: NVD-02-03` and add the contact number.
![Step 4 screenshot: review the generated unit and contact field.](manual_assets/screenshots/04c-add-member-step-4.png)
5. Click the save button to add the member record.
![Step 5 screenshot: save the member form.](manual_assets/screenshots/04c-add-member-step-5.png)
6. Confirm that `Maria Santos` now appears in the member directory.
![Step 6 screenshot: the saved member appears in the directory.](manual_assets/screenshots/04c-add-member-step-6.png)

### Expected Output

- the new member appears in the directory
- the member inherits the current active monthly due for display and ledger processing
- the member can now be linked to documents, payments, rentals, and RFID

![Figure 5. Example output after a new member is added to the directory.](manual_assets/screenshots/04b-member-added-output.png)

## 6. Financial Section

The Financial section handles the monthly due schedule, member payments, standing, transactions, payment plans, rentals, construction bond monitoring, collection monitoring, accounts receivable, and rental proceeds tracking.

![Figure 5. Financial section showing payment posting, income totals and averages, collection rate, member standing, accounts receivable, payment plans, and rental proceeds.](manual_assets/screenshots/05-financial-operations.png)

Figure 5 is the quickest full financial reference.
It shows the payment form, the income and expense comparison with totals and averages, the collection-rate cards, the monthly collection snapshot, and the receivable side used for follow-up.

### Financial Graph Meanings

- `Income vs Expenses`: compares posted income against expense entries across recent months. Use it to see whether the HOA is operating at a surplus or if expenses are catching up.
- `Income Totals & Averages`: shows the recent posted income and expense totals and the average monthly amount beside the comparison chart.
- `Member Standing Mix`: shows the percentage of total members who are `Good Standing`, `Delinquent`, or `Dormant` for the selected period.
- `Collection by Month`: shows how much collection activity was recorded each month and can be compared with the receivable side.

How to read these graphs:

- when `Income` stays above `Expenses`, the HOA is collecting more than it is spending in the tracked window
- compare the total and average badges with the chart so you can see both the visual trend and the actual amounts
- when the `Delinquent` or `Dormant` share grows in `Member Standing Mix`, follow-up on unpaid accounts may be needed
- when `Collection by Month` rises or falls sharply, compare it with due changes, payment posting, and member standing

### Main Parts

- `Post Payment`
- `Record Transaction`
- `Monthly Due Schedule`
- `Payment Plans`
- `Rentals`
- `Collection Rate`
- `Monthly Collection Snapshot`
- `Construction Bond Monitor`
- `Rental Proceeds`
- `Member Standing Mix`
- `Member Standing`

### What Each Part Means

- `Post Payment`: records dues or arrears payments to the member ledger.
- `Record Transaction`: records operational entries such as general income, expenses, parking fees, rental income, fines, construction bond, admin fee, and construction bond return.
- `Monthly Due Schedule`: stores the official shared monthly due changes with effective dates, endorsement, and approval.
- `Payment Plans`: converts a member's actual outstanding balance into a fixed installment plan.
- `Rentals`: creates rental items and rental orders for parking, clubhouse, basketball court, tables, and chairs.
- `Collection Rate`: shows how many members are fully paid in the selected period and how much of the due amount was collected.
- `Monthly Collection Snapshot`: shows monthly collected amounts, paid-member counts, collection rate, and accounts receivable.
- `Construction Bond Monitor`: tracks held bond amounts, release-pending bonds, returned bonds, and still-unrequested bonds.
- `Rental Proceeds`: summarizes rental earnings by period and by type.
- `Member Standing Mix`: shows the percentage mix of `Good Standing`, `Delinquent`, and `Dormant`.
- `Member Standing`: lists the member records under the selected standing period and filter.

### 6A. Set The Shared Monthly Due Schedule

Use `Monthly Due Schedule` when the HOA changes the shared monthly due for all members.
This can be changed any time, including mid-year, after endorsement and approval by the Board of Directors and Officers.

1. Open `Financial`.
2. Go to the `Monthly Due Schedule` card.
3. Set the `Effective Date`.
4. Enter the new `Monthly Due (Php)`.
5. Fill `Endorsed By`.
6. Fill `Approved By`.
7. Add `Notes` if there is a board resolution or remark.
8. Click `Save Due Rate`.

### Example

Example: the Board endorses a new due rate for `July 1, 2026`, and `Treasurer Nina Reyes` saves the new shared monthly due of `Php 1,000`

1. Set `Effective Date` to `2026-07-01`.
![Step 1 screenshot: set the effective date.](manual_assets/screenshots/05b-monthly-due-step-1.png)
2. Enter `1000` in `Monthly Due (Php)`.
![Step 2 screenshot: enter the monthly due amount.](manual_assets/screenshots/05b-monthly-due-step-2.png)
3. Enter `Board Finance Committee` in `Endorsed By`.
![Step 3 screenshot: enter the endorsed-by field.](manual_assets/screenshots/05b-monthly-due-step-3.png)
4. Enter `Board of Directors` in `Approved By`.
![Step 4 screenshot: enter the approved-by field.](manual_assets/screenshots/05b-monthly-due-step-4.png)
5. Save the due rate.
![Step 5 screenshot: click Save Due Rate.](manual_assets/screenshots/05b-monthly-due-step-5.png)

### Expected Output

- the new due rate appears in the saved rate-history list
- the latest effective date becomes the active deduction rate
- future monthly deductions use the new amount even when the change happens mid-year

![Visual for the monthly due schedule expected output.](manual_assets/screenshots/05b-financial-output.png)

### 6B. Post A Member Payment

Use `Post Payment` to record what the member actually paid.
The payment is written to the member ledger, and the system decides how it affects the account based on the selected payment scope.

How the logic works:

- each month adds the shared monthly due to the member ledger
- `Current Due` payments must be equal to or greater than the active monthly due
- `Outstanding Balance` payments reduce the total arrears balance directly
- current dues and valid excess become running credit
- any extra credit can carry forward to the next month or next year
- coverage options may be `monthly`, `quarterly`, `semi-annual`, `yearly`, or `up-to-date`
- new members do not inherit old unpaid months before their joined date
- a new member's first dues payment must cover at least `6 months advance + Php 1,000 membership fee`

1. Open `Financial`.
2. In the `Post Payment` card, choose the member from `Select Member`.
3. Enter the payment amount in `Amount (Php)`.
4. Choose the correct payment scope:
   `Current Due` if the payment is for the active monthly dues.
   `Outstanding Balance` if the payment is intended to reduce old arrears.
5. Choose the coverage mode when the payment is for dues.
6. Optionally enter `Payment Method`.
7. Optionally enter `Reference No.` for receipt or official reference tracking.
8. Click `Post Payment`.

### Example

Example: the active monthly due is `Php 650` and `Maria Santos` pays `Php 2,000` as a current-due payment

1. Confirm the active due rate in `Monthly Due Schedule` before posting the payment.
![Step 1 screenshot: confirm the active due rate first.](manual_assets/screenshots/05c-post-payment-step-1.png)
2. In `Post Payment`, select `Maria Santos`.
![Step 2 screenshot: select the member.](manual_assets/screenshots/05c-post-payment-step-2.png)
3. Enter `2000` in `Amount (Php)`.
![Step 3 screenshot: enter the payment amount.](manual_assets/screenshots/05c-post-payment-step-3.png)
4. Keep the scope as `Current Due` and the coverage set to the correct dues option.
![Step 4 screenshot: choose the scope and coverage.](manual_assets/screenshots/05c-post-payment-step-4.png)
5. Add the payment method and reference number if available.
![Step 5 screenshot: review payment method and reference fields.](manual_assets/screenshots/05c-post-payment-step-5.png)
6. Click `Post Payment`.
![Step 6 screenshot: click Post Payment.](manual_assets/screenshots/05c-post-payment-step-6.png)
7. Review the refreshed standing and finance panels after the payment is saved.
![Step 7 screenshot: review the refreshed standing after saving.](manual_assets/screenshots/05c-post-payment-step-7.png)

### Expected Output

- the payment is saved successfully
- the payment appears in recent financial transactions
- the member standing refreshes automatically
- any valid excess appears as carry-forward credit in the ledger and standing view

![Figure 7. Focused output after a payment is posted and the finance panels refresh.](manual_assets/screenshots/05d-post-payment-output.png)

### 6C. Understand Member Standing

The system now uses these standing labels:

- `Good Standing`: no balance, or balance up to `3 months` worth of the active monthly due
- `Delinquent`: the member is paying, but the outstanding balance is more than `3 months` worth of the active monthly due
- `Dormant`: old member with arrears and no payment activity

Important:

- new members do not start with old unpaid months before their joined date
- a member is only treated as `Dormant` when dues have been running for that member and no payment activity exists
- the `Member Standing Mix` doughnut and the `Member Standing` list now use the same period selector
- the `Collection Rate`, `Members Paid`, and `Accounts Receivable` cards use that same selected period
- period options are `Monthly`, `Quarterly`, `Semi-Annual`, `Yearly`, and `Up-to-Date`
- `Up-to-Date` means from the saved fiscal-year start up to the current date

How to use the standing period selector:

1. Open `Financial`.
2. Go to the `Member Standing Mix` chart.
3. Choose `Monthly`, `Quarterly`, `Semi-Annual`, `Yearly`, or `Up-to-Date`.
4. Review the chart percentages.
5. Check the `Member Standing` table below.
6. Confirm the same period label appears in both places.

Example period logic:

- if fiscal year starts on `February 1`
- and today is `April 2`
- then `Up-to-Date` means `February 1` up to `April 2`
- in the chart and standing list, this appears as the fiscal period from `Feb` to `Apr`

### Example

Example: `Treasurer Nina Reyes` checks the current fiscal-period standing before the monthly finance meeting

1. Open `Financial`.
2. In `Member Standing Mix`, choose `Up-to-Date`.
3. Review the percentage of `Good Standing`, `Delinquent`, and `Dormant`.
4. Notice whether `Dormant` or `Delinquent` has grown compared with the previous review.
5. Scroll to `Member Standing`.
6. Confirm the same period is being used in the list.
7. Filter to `Delinquent` if the board wants only the accounts that still have active payment activity.
8. Filter to `Dormant` if the office wants the older accounts with no payment activity at all.

![Visual for the member-standing example.](manual_assets/screenshots/05h-standing-output.png)

### Expected Output

- the doughnut chart updates based on the selected period
- the percentage note updates for `Good`, `Delinquent`, and `Dormant`
- the total-member count above the chart stays aligned with the chart values
- the collection cards beside the chart update to the same period
- the `Member Standing` list refreshes using the same period window
- the standing filter can still isolate only `Good Standing`, `Delinquent`, or `Dormant`

![Visual for the member-standing expected output.](manual_assets/screenshots/05h-standing-output.png)

### 6D. Record Transactions

Use `Record Transaction` for operational income or expense entries that are not normal member payment posting.

Common uses:

- general office income
- general expenses
- construction bond
- admin fee
- rentals, parking, and fines

Important:

- `Construction Bond` is a held amount, not normal office income
- `Admin Fee` is office income
- expense entries should include a clear description such as food and drinks, office consumables, meeting expenses, or travel expenses

The transaction form is now flow-based.
The selected `Transaction Flow` changes the labels and hints so staff can see the exact process they are encoding.

What the controls mean:

- `Transaction Flow`: chooses whether the entry is General, Rental Income, Parking Fee, Fine / Penalty, Construction Bond, Admin Fee, or Construction Bond Return.
- `Entry Type`: shows whether the selected flow is `Income` or `Expense`. Some flows are fixed automatically.
- `Amount`: the money value to be posted.
- `Member`: links the entry to a member when applicable.
- `Related Document ID`: links the transaction to the related work permit or release form when the flow needs document tracking.
- `Description`: stores the operational reason for the entry.

### Example

Example: record the `Php 500` `Admin Fee` for `Maria Santos` under canopy permit package `20263-001`

1. In `Record Transaction`, set `Transaction Flow` to `Admin Fee` and note that `Entry Type` becomes fixed to `Income`.
![Step 1 screenshot: choose the transaction flow.](manual_assets/screenshots/05e-transaction-step-1.png)
2. Enter `500` in `Amount`.
![Step 2 screenshot: enter the amount.](manual_assets/screenshots/05e-transaction-step-2.png)
3. Select `Maria Santos` as the member.
![Step 3 screenshot: select the member.](manual_assets/screenshots/05e-transaction-step-3.png)
4. Enter the related work-permit document ID for package `20263-001`.
![Step 4 screenshot: enter the related document ID.](manual_assets/screenshots/05e-transaction-step-4.png)
5. Add a short description such as `Canopy permit admin fee`.
![Step 5 screenshot: enter the description.](manual_assets/screenshots/05e-transaction-step-5.png)
6. Click `Save Transaction`.
![Step 6 screenshot: click Save Transaction.](manual_assets/screenshots/05e-transaction-step-6.png)

### Expected Output

- the transaction appears in the financial ledger
- permit-linked fees are tied to the accomplished permit package

![Visual for the transaction expected output.](manual_assets/screenshots/05e-transaction-output.png)

### 6E. Payment Plans

Use payment plans when a member has a real outstanding balance that must be spread across fixed terms.
The plan total is not typed manually.
The app reads the member's current outstanding balance and uses that as the full plan amount.

### Example

Example: `Brian Santos` has `Php 10,124.50` outstanding and asks for a `24-month` payment plan

1. In `Payment Plans`, select `Brian Santos`.
![Step 1 screenshot: select the member for the payment plan.](manual_assets/screenshots/05f-payment-plan-step-1.png)
2. Review the outstanding balance that will become the full plan total.
![Step 2 screenshot: review the outstanding balance.](manual_assets/screenshots/05f-payment-plan-step-2.png)
3. Choose `24 months` as the plan term.
![Step 3 screenshot: choose the plan term.](manual_assets/screenshots/05f-payment-plan-step-3.png)
4. Set the `Start Month` for the first installment.
![Step 4 screenshot: set the start month.](manual_assets/screenshots/05f-payment-plan-step-4.png)
5. Enter a plan title such as `Brian Santos 24-Month Recovery Plan`.
![Step 5 screenshot: enter the plan title.](manual_assets/screenshots/05f-payment-plan-step-5.png)
6. Click `Create Payment Plan`.
![Step 6 screenshot: click Create Payment Plan.](manual_assets/screenshots/05f-payment-plan-step-6.png)

### Expected Output

- the full outstanding balance becomes the plan total automatically
- the plan appears in the payment-plan list with the chosen term
- each installment is tracked separately
- `Pay Next` updates the next unpaid installment and the plan status

![Visual for the payment-plan expected output.](manual_assets/screenshots/05f-payment-plan-output.png)

### 6F. Rentals

Rental rules in the current build are:

- parking: `Php 200/day` or `Php 3,500/month`
- clubhouse: `Php 1,500` for the first 5 hours, `Php 150/hour` after, plus `Php 500` refundable cash bond
- basketball court: `Php 1,500` per booking
- tables: `Php 100` each
- chairs: `Php 10` each

Operational rules:

- parking may be `daily` or `monthly`
- clubhouse and basketball are event-style reservations with definite date and time
- tables and chairs have fixed rates and no PDF form

### Example

Example: create a clubhouse rental for `Ana Rivera`'s birthday celebration from `1:00 PM` to `7:00 PM`

1. Choose `Clubhouse` as the rental type.
![Step 1 screenshot: choose the rental type.](manual_assets/screenshots/05g-rental-step-1.png)
2. Enter `Ana Rivera`'s member ID.
![Step 2 screenshot: enter the member ID.](manual_assets/screenshots/05g-rental-step-2.png)
3. Choose the reservation term that applies to the booking.
![Step 3 screenshot: choose the rental term.](manual_assets/screenshots/05g-rental-step-3.png)
4. Enter the reservation date and time for the event.
![Step 4 screenshot: enter the reservation date and time.](manual_assets/screenshots/05g-rental-step-4.png)
5. Add any notes needed for the request.
![Step 5 screenshot: enter notes before saving the rental.](manual_assets/screenshots/05g-rental-step-5.png)
6. Click `Create Rental Order`.
![Step 6 screenshot: click Create Rental Order.](manual_assets/screenshots/05g-rental-step-6.png)
7. Review the saved rental order in the list.
![Step 7 screenshot: the saved rental order appears in the list.](manual_assets/screenshots/05g-rental-step-7.png)

### Expected Output

- the rental order appears in the rental list
- the rate uses the HOA rule automatically
- documentation rules are checked before final acceptance when a required form applies

![Visual for the rental expected output.](manual_assets/screenshots/05g-rental-output.png)

### 6G. Monitor Construction Bonds And Rental Proceeds

Use the financial monitoring panels to quickly check:

- how many permit packages were processed this month, quarter, and year
- how many works were completed through approved bond-release forms
- how much construction bond is still being held
- how much bond has not yet been requested for release
- the collection rate for the selected period
- how many members are fully paid for the selected period
- how much accounts receivable remains for the selected period
- how much was collected and how many members paid in each recent month
- how much rental income came from parking, clubhouse, basketball court, tables, chairs, or other rentals

Example: `Staff Leo Ramos` wants a quick financial-monitoring view before preparing the quarterly report

1. Open `Financial`.
2. Review `Construction Bond Monitor` for recent permit-package bond status such as `Held`, `Release Pending`, or `Released`.
3. Review the `Collection Rate`, `Members Paid`, and `Accounts Receivable` cards for the selected standing period.
4. Review `Monthly Collection Snapshot` to see which months had stronger collection and which still have higher receivables.
5. Review `Rental Proceeds` for the selected `Quarter`.
6. Check whether parking or clubhouse made up most of the rental income in the selected period.
7. Compare the period totals and type totals before opening `Reports`.

Expected output:

- recent construction-bond packages show whether the bond is still held, pending release, or already released
- collection cards show the selected-period payment rate, fully paid members, and receivable amount
- the monthly collection snapshot shows collected amount, paid members, and receivables month by month
- rental proceeds are broken down by type for the chosen period
- totals can be matched against the Reports section export

![Visual for the financial monitoring panels.](manual_assets/screenshots/05-financial-operations.png)

### Meaning Of The Monitoring Panels

- `Construction Bond Monitor`: shows whether a construction bond is still held, already requested for release, already released, or still waiting for member action.
- `Rental Proceeds`: shows the totals for the current `Month`, `Quarter`, or `Year` and helps staff compare income by rental type such as parking, clubhouse, basketball court, tables, and chairs.
- `Cash Turnover`: shows the recorded cash-in and cash-out summary for the selected date range and keeps saved turnover snapshots for office checking.

## 7. RFID Monitoring Section

Use the RFID section for card enrollment, meeting attendance, access status, access logs, and incident review.

### RFID At A Glance

![RFID overview diagram showing how one card tap becomes enrollment, attendance, or access records inside the dashboard.](manual_assets/screenshots/06d-rfid-overview-diagram.png)

![Figure 6. RFID monitoring section with meeting attendance and live monitoring panels.](manual_assets/screenshots/06-security-rfid.png)

### Main Parts

- `RFID Card Enrollment`
- `Meeting Attendance`
- `Access Status`
- `Access Log`
- `Incidents`

### What Each Part Means

- `RFID Card Enrollment`: links a physical RFID card to a member or admin account.
- `Meeting Attendance`: starts a meeting session and records attendance by card tap.
- `Access Status`: shows live RFID-related counts such as active cards and recent activity.
- `Access Log`: shows recorded entry and exit events.
- `Incidents`: shows unusual, denied, inactive, or off-hours events for review.

### 7A. Enroll A Card To A Member Or Admin

1. Open `RFID`.
2. In the `RFID Card Enrollment` card, choose `Homeowner / Member` or `Admin Account`.
3. Select the target account from the dropdown.
4. Use `Test Local Reader` first if you want to confirm that the scanner is connected.
5. Click `Start Capture`.
6. Tap the RFID card on the reader and keep it still until the scan completes.
7. Wait until the `Captured Card` field shows the UID.
8. Click `Assign Card`.

![Step-by-step RFID enrollment snippets from account selection to card assignment.](manual_assets/screenshots/06e-rfid-enrollment-flow.png)

### Example

Example: assign a new RFID card to member `Ana Rivera`

1. Set the target type to `Homeowner / Member`.
![Step 1 screenshot: choose the target type.](manual_assets/screenshots/06e-rfid-enrollment-step-1.png)
2. Select `Ana Rivera`.
![Step 2 screenshot: choose the target account.](manual_assets/screenshots/06e-rfid-enrollment-step-2.png)
3. Click `Test Local Reader` if the reader was just plugged in.
![Step 3 screenshot: start capture.](manual_assets/screenshots/06e-rfid-enrollment-step-3.png)
4. Click `Start Capture`.
![Step 4 screenshot: wait for the captured UID to appear.](manual_assets/screenshots/06e-rfid-enrollment-step-4.png)
5. Tap the card and wait for the UID to appear.
![Step 5 screenshot: click Assign Card.](manual_assets/screenshots/06e-rfid-enrollment-step-5.png)
6. Click `Assign Card`.

### Expected Output

- the UID appears in `Captured Card`
- the card is linked to the selected account
- the member can now use that card in meeting attendance and access scan flows

![Figure 7. Example output after an RFID UID is captured and ready for assignment.](manual_assets/screenshots/06b-rfid-enrollment-output.png)

### 7B. Run Meeting Attendance

1. Open `RFID`.
2. In `Meeting Attendance`, enter a session title.
3. Click `Start New Session`.
4. Use `Scan Attendance` and tap member cards one by one, waiting for the success message before the next tap.
5. Click `Close Active Session` when done.

![Step-by-step RFID attendance snippets from session setup to recorded attendance.](manual_assets/screenshots/06f-rfid-attendance-flow.png)

### Example

Example: run attendance for `HOA General Meeting - April 2026` so members like `Maria Santos`, `Ana Rivera`, and `Brian Santos` can be recorded by card tap

1. Enter `HOA General Meeting - April 2026` as the session title.
![Step 1 screenshot: enter the session title.](manual_assets/screenshots/06f-rfid-attendance-step-1.png)
2. Click `Start New Session`.
![Step 2 screenshot: start the session.](manual_assets/screenshots/06f-rfid-attendance-step-2.png)
3. Ask `Maria Santos`, `Ana Rivera`, and `Brian Santos` to tap their cards one at a time.
![Step 3 screenshot: use Scan Attendance.](manual_assets/screenshots/06f-rfid-attendance-step-3.png)
4. Confirm that the attendance count increases after each valid tap.
![Step 4 screenshot: review the attendance count.](manual_assets/screenshots/06f-rfid-attendance-step-4.png)
5. Click `Close Active Session` after the last member is recorded.
![Step 5 screenshot: the saved session appears in the session list.](manual_assets/screenshots/06f-rfid-attendance-step-5.png)

### Expected Output

- the active session title appears
- attendance count increases after valid scans
- the session moves into recent sessions after closing

![Visual for the meeting-attendance expected output.](manual_assets/screenshots/06c-security-activity-output.png)

### 7C. Review Access Logs And Incidents

1. Open `RFID`.
2. Review `Access Status` for reader and active-card counts.
3. Open `Access Log` to check recorded entry and exit activity.
4. Open `Incidents` to review unusual, denied, inactive, or off-hours events.

![Visual for RFID access logs and incident review.](manual_assets/screenshots/06c-security-activity-output.png)

### Example

Example: `Admin Leo Ramos` checks whether there were unusual RFID events on `April 9, 2026`

1. Open `RFID`.
2. Look at `Incidents Today`.
3. Review the newest records in `Access Log`.
4. Open `Incidents` if the count is not zero.
5. Check whether the event was `Denied`, `Inactive`, or `Off-Hours`.

![Visual for the RFID activity example.](manual_assets/screenshots/06-security-rfid.png)

### Expected Output

- current access activity appears in `Access Log`
- unusual, denied, inactive, or off-hours events appear in `Incidents`

![Visual for the access-scan expected output.](manual_assets/screenshots/06c-security-activity-output.png)

## 8. Documents Section

Use Documents for uploads, HOA templates, HOA form export, permit-package tracking, release follow-up, work permit processing, and permit delivery.

![Figure 7. Documents section with counts, filters, upload tools, rules, and permit processing.](manual_assets/screenshots/07-documents-library.png)

### Main Parts

- document count cards
- document filters
- `Document Tools`
- `Rules`
- `Templates`
- `Permit Packages`
- `Release Follow-ups`
- `Work Permit Review`
- `Construction Bond`
- `Permit Delivery`

### What Each Part Means

- `Document count cards`: summarize how many records are pending, approved, rejected, or total.
- `Document filters`: narrow the library by category, status, or search value.
- `Document Tools`: contains the upload form and form-builder tab.
- `Rules`: explains the built-in HOA validation logic for the selected form type.
- `Templates`: lists which HOA files or app-native forms are available.
- `Permit Packages`: groups related work permit documents under one reference number.
- `Release Follow-ups`: lists completed works that still need construction bond release handling.
- `Work Permit Review`: stores checklist compliance such as layout, contractor, workers, IDs, and signatures.
- `Construction Bond`: stores the held bond and the admin fee tied to the selected permit package.
- `Permit Delivery`: sends the fully approved permit package to the recipient.

![Figure 7A. Focused upload, rules, and templates panel.](manual_assets/screenshots/07f-documents-upload-rules-focus.png)

![Figure 7B. Focused permit packages panel.](manual_assets/screenshots/07g-documents-permit-packages-focus.png)

![Figure 7C. Focused permit monitoring panel.](manual_assets/screenshots/07h-documents-work-permit-review-focus.png)

![Figure 7D. Focused permit delivery panel.](manual_assets/screenshots/07i-documents-permit-delivery-focus.png)

### 8A. Manual Upload

1. Open `Documents`.
2. Stay on the `Upload` tool tab.
3. Enter the optional display name if you want a clearer file label in the library.
4. Choose the correct `Document Type`.
5. Enter the `Member ID` when the selected document is member-bound.
6. Choose the file from the computer.
7. Review the rule hint under the form.
8. Click `Upload File`.

### Example

Example: upload the scanned signed `Work Permit` of `Maria Santos` for canopy package `20263-001`

1. Choose `Work Permit` as the document type.
![Step 1 screenshot: choose the document type.](manual_assets/screenshots/07c-document-upload-step-1.png)
2. Enter `Maria Santos`'s member ID.
![Step 2 screenshot: enter the member ID.](manual_assets/screenshots/07c-document-upload-step-2.png)
3. Choose the scanned PDF or image file for the signed permit.
![Step 3 screenshot: choose the source file.](manual_assets/screenshots/07c-document-upload-step-3.png)
4. Click `Upload File`.
![Step 4 screenshot: click Upload File.](manual_assets/screenshots/07c-document-upload-step-4.png)
5. Review the uploaded file in the document library.
![Step 5 screenshot: the uploaded file appears in the library.](manual_assets/screenshots/07c-document-upload-step-5.png)

### Expected Output

- the file appears in the document library
- the member link allows the permit rules to track it

![Focused visual for the uploaded-document output.](manual_assets/screenshots/07j-documents-uploaded-output-focus.png)

### 8B. Shared Permit Package Reference

The current build uses one shared reference number for:

- Work Permit
- ConsBond Form
- Gate Pass

Format:

- `YYYYM-###`

Example:

- `Maria Santos` files a canopy package on March 30, 2026 and the package reference becomes `20263-001`
- the `Work Permit`, `ConsBond Form`, and `Gate Pass` for that same canopy package all use `20263-001`

![Focused visual for the shared permit-reference example.](manual_assets/screenshots/07g-documents-permit-packages-focus.png)

### Expected Output

- the package is tracked as one permit set
- approval checks use the shared reference, not only the member ID

![Focused visual for the permit-package ready output.](manual_assets/screenshots/07k-documents-package-ready-output-focus.png)

### 8C. Work Permit Package Rules

The built-in rules are:

- `Work Permit`, `ConsBond Form`, and `Gate Pass` must belong to the same shared package reference
- `Work Permit` approval depends on the checked construction requirements and the full package being present
- `Construction Bond` approval depends on the recorded construction bond and construction admin fee
- `Gate Pass` approval depends on the related `Work Permit` and `Construction Bond` already being approved
- `Construction Bond Release` is required after construction is done
- permit processing must include requirement checks plus construction bond and admin fee recording

The work permit review now also checks form-based requirements such as:

- contractor details
- workers list
- layout or drawing
- other stipulated requirements written in the form

### 8D. Work Permit Review And Construction Bond

1. Open `Documents`.
2. Go to `Permit Monitoring`.
3. Select the pending permit package from the shared dropdown.
4. In `Work Permit Review`, check the compliance items listed in the form, such as layout or design, contractor details, workers, IDs, and signatures.
5. Save `Work Permit Review`.
6. In `Construction Bond`, enter the `Construction Bond` amount based on the work classification.
7. Enter the `Admin Fee`.
8. Save `Construction Bond`.
9. Confirm in the Financial section that the related entries were recorded correctly.

### Example

Example: process `Maria Santos` canopy permit package `20263-001`

1. Review the uploaded `Work Permit`, `ConsBond Form`, and `Gate Pass`.
![Step 2 screenshot: review the uploaded forms first.](manual_assets/screenshots/07d-work-permit-step-1.png)
2. Confirm that the forms share the package reference `20263-001`.
![Step 3 screenshot: review the package reference.](manual_assets/screenshots/07d-work-permit-step-2.png)
3. Select the pending permit package from the monitoring dropdown.
![Step 1 screenshot: choose the permit package.](manual_assets/screenshots/07d-work-permit-step-3.png)
4. Complete the `Work Permit Review` checklist and save the review.
![Step 4 screenshot: save the work permit review.](manual_assets/screenshots/07d-work-permit-step-4.png)
5. In `Construction Bond`, enter `Php 2,000` as the `Construction Bond` and `Php 500` as the `Admin Fee`, then save.
![Step 5 screenshot: enter the construction bond and admin fee, then save.](manual_assets/screenshots/07d-work-permit-step-5.png)

### Expected Output

- the permit package becomes ready for approval only if all required documents and checks are present
- the construction bond is tracked as a held amount
- the admin fee appears in Financial `Transactions`

![Figure 8. Focused output showing the saved permit-monitoring state.](manual_assets/screenshots/07m-documents-processing-output-focus.png)

### 8E. Construction Bond Release Follow-Up

Use `Release Follow-ups` to see which members still need to file `Construction Bond Release` after approved construction work.

### Example

Example: `Maria Santos` already finished canopy work, but no `Construction Bond Release` has been filed yet

1. Open `Release Follow-ups`.
2. Search for `Maria Santos` or the package reference `20263-001`.
3. Confirm that the completed work still has no recorded release request.
4. Use the list as the office follow-up reminder.

![Focused visual for the construction-bond-release follow-up example.](manual_assets/screenshots/07l-documents-release-followup-output-focus.png)

### Expected Output

- the member appears in `Release Follow-ups`

![Focused visual for the construction-bond-release expected output.](manual_assets/screenshots/07l-documents-release-followup-output-focus.png)

### 8F. Permit Delivery

Use this after approval is complete.

1. Open `Permit Delivery`.
2. Select the approved work permit.
3. Choose the channel.
4. Review or enter the recipient.
5. Add an optional message.
6. Send the permit.

Example: send the approved permit package of `Maria Santos` to `maria.santos@example.com` after `Construction Bond`, `Work Permit`, and `Gate Pass` are all approved

1. Choose the approved permit package of `Maria Santos`.
![Step 1 screenshot: choose the approved package.](manual_assets/screenshots/07i-permit-delivery-step-1.png)
2. Choose the delivery channel.
![Step 2 screenshot: choose the delivery channel.](manual_assets/screenshots/07i-permit-delivery-step-2.png)
3. Review `maria.santos@example.com` as the delivery recipient.
![Step 3 screenshot: review the recipient email.](manual_assets/screenshots/07i-permit-delivery-step-3.png)
4. Add a short note such as `Approved canopy package attached`.
![Step 4 screenshot: enter the delivery message.](manual_assets/screenshots/07i-permit-delivery-step-4.png)
5. Click `Send Package`.
![Step 5 screenshot: click Send Package.](manual_assets/screenshots/07i-permit-delivery-step-5.png)

### Expected Output

- a delivery record appears in permit delivery history
- the member email is prefilled when available

![Focused visual for the permit-delivery expected output.](manual_assets/screenshots/07n-documents-permit-delivered-output-focus.png)

## 9. HOA Form Builder

The HOA Form Builder fills the original HOA files stored in `HOAFiles`.
It does not generate a random form layout.

![Figure 8. HOA Form Builder with guided fields and signature capture area.](manual_assets/screenshots/08-form-builder.png)

### Supported Forms

- Complaint Form
- Work Permit
- ConsBond Form
- Gate Pass
- Construction Bond Release
- Parking Rental Form
- Clubhouse Rental Form
- Basketball Court Rental Form
- Annex A Guest List
- Tables and Chairs Rental

### General Steps

1. Open `Documents`.
2. Switch to `Form Builder`.
3. Select the HOA form.
4. Select the member when applicable.
5. Fill the guided fields.
6. Add the signatory name and role.
7. Draw the signature if needed.
8. Click `Export Form`.

### Example

Example: create a complaint form for `Liza Cruz` about late-night disturbance near `Blk 5 Lot 8`

1. Choose `Complaint Form`.
![Step 1 screenshot: choose the HOA form.](manual_assets/screenshots/08h-form-builder-step-1.png)
2. Select the member if applicable.
![Step 2 screenshot: select the member.](manual_assets/screenshots/08h-form-builder-step-2.png)
3. Enter the complaint type and narrative.
![Step 3 screenshot: fill the guided fields.](manual_assets/screenshots/08h-form-builder-step-3.png)
4. Enter `Liza Cruz` as the signatory name.
![Step 4 screenshot: enter the signatory details.](manual_assets/screenshots/08h-form-builder-step-4.png)
5. Click `Export Form`.
![Step 5 screenshot: click Export Form.](manual_assets/screenshots/08h-form-builder-step-5.png)

### Expected Output

- the exported file uses the original HOA design
- the completed form is saved into the document records

![Figure 9. Example output after an HOA form export is completed.](manual_assets/screenshots/08b-form-builder-output.png)

### Sample Exported HOA PDF Output

The previews below show the actual PDF pages produced by the application when HOA forms are exported from the Form Builder.

![Complaint Form exported PDF output.](manual_assets/screenshots/08c-complaint-pdf-output.png)

![Work Permit exported PDF output.](manual_assets/screenshots/08d-work-permit-pdf-output.png)

![ConsBond Form exported PDF output.](manual_assets/screenshots/08e-consbond-pdf-output.png)

![Gate Pass exported PDF output.](manual_assets/screenshots/08f-gate-pass-pdf-output.png)

![Parking Rental Form exported PDF output.](manual_assets/screenshots/08g-parking-rental-pdf-output.png)

### Gate Pass Note

The gate pass item manifest now supports easier row-based entry for:

- description
- quantity
- unit

### Expected Output

- exported manifest lines stay aligned inside the correct `DESCRIPTION`, `QUANTITY`, and `UNIT` cells

![Visual for the gate-pass manifest expected output.](manual_assets/screenshots/08b-form-builder-output.png)

## 10. Approvals Section

Use Approvals for final document review and decision-making.

![Figure 9. Approvals queue showing pending records and approval actions.](manual_assets/screenshots/09-approvals-queue.png)

### How To Use It

1. Open `Approvals`.
2. Review pending records.
3. Open the target document.
4. Approve or reject it.
5. Add remarks if needed.

### What Each Part Means

- `Pending queue`: shows the records that still need an approval decision.
- `Record details`: shows the selected document information, linked member, and status context.
- `Approve / Reject controls`: records the final action and remarks of the approver.

### Example

Example: `Approver Carla Mendoza` reviews and approves `Maria Santos` canopy permit package `20263-001`

1. Open the work permit record.
![Step 1 screenshot: review the pending approval card.](manual_assets/screenshots/09c-approvals-step-1.png)
2. Confirm that Work Permit, ConsBond Form, and Gate Pass exist under the same package reference.
![Step 2 screenshot: the approve action is available.](manual_assets/screenshots/09c-approvals-step-2.png)
3. Confirm work-permit processing was completed.
![Step 3 screenshot: the reject action is also available if needed.](manual_assets/screenshots/09c-approvals-step-3.png)
4. Approve `Construction Bond` first when its bond and admin fee are already recorded.
![Step 4 screenshot: the decision is written to approval history.](manual_assets/screenshots/09c-approvals-step-4.png)
5. Approve `Work Permit` after the checklist is complete.
6. Approve `Gate Pass` last.

### Expected Output

- the permit leaves the pending queue
- approval history records the action
- the permit can now be delivered from the Documents section

![Visual for the approvals expected output.](manual_assets/screenshots/09b-approvals-output.png)

## 11. Reports And Exports

Use Reports to download summaries and trend data from the live dashboard records.

![Figure 10. Reports area with trend charts and download actions.](manual_assets/screenshots/10-reports-center.png)

### Reports Graph Meanings

- `Financial Trend (Last 6 Months)`: compares recent financial movement over the last six months. Use it to see whether income and expenses are improving, stable, or declining.
- `Security Access Trend (Last 12 Days)`: shows the recent RFID access-event pattern so admins can quickly spot unusual changes in activity volume.
- `Rental Proceeds by Type`: shows the last six months of paid rental proceeds split by category.
- `Rental Period Breakdown`: summarizes the currently selected period and shows how much each rental type contributed to the total.

How to read the reports graphs:

- a steady upward finance trend suggests stronger posting or collections over time
- sudden drops in finance activity may mean fewer collections or delayed entries
- spikes in security access trend should be checked against logs or incidents
- taller rental bars for one type mean that category contributed more rental income in that month

### Main Parts

- `Financial Trend`
- `Security Access Trend`
- `Rental Proceeds by Type`
- `Rental Period Breakdown`
- `Report Export Buttons`

### What Each Part Means

- `Financial Trend`: compares recent income and expense movement so the HOA can see whether financial activity is improving or weakening.
- `Security Access Trend`: shows the access-event pattern over recent days for quick RFID activity review.
- `Rental Proceeds by Type`: breaks rental income down by category such as parking, clubhouse, basketball court, tables, chairs, and other rentals.
- `Rental Period Breakdown`: shows the currently selected rental period totals in one summary card area.
- `Report Export Buttons`: download files from the same records shown in the dashboard.

### Common Exports

- members report
- financial summary
- rental proceeds report
- security audit
- cash turnover report
- audit trail CSV
- payment workbook export

### Meaning Of Each Export File

- `Members Report`: exports the current member list with member details such as name, unit, contact information, status, and other member-record fields used by the dashboard.
- `Financial Summary CSV`: exports financial entries and summary-ready data used for collections, expenses, balances, and finance review.
- `Rental Proceeds CSV`: exports rental proceeds by type so staff can review parking, clubhouse, basketball court, tables, chairs, and other rental income.
- `Security Audit CSV`: exports RFID-related security records such as access logs and incident-related review data.
- `Cash Turnover CSV`: exports the saved cash-turnover summary used for office cash reconciliation by date range.
- `Audit Trail CSV`: exports admin activity history such as create, update, delete, login, logout, restore, and other recorded system actions.
- `Payment Workbook Export`: exports payment records into an Excel workbook format for offline finance review or presentation.

How to use the exported files:

- open the CSV or workbook in Excel or another spreadsheet tool
- use filters to group by date, member, record type, or category
- compare exported totals with the on-screen dashboard totals
- keep exported files as snapshots for monthly, quarterly, or yearly reporting when needed

### Example

Example: `Treasurer Nina Reyes` exports the rental proceeds report for the quarterly board meeting

1. Use `Member Statistics` when a current member list is needed.
![Step 1 screenshot: member report export button.](manual_assets/screenshots/10b-reports-step-1.png)
2. Use `Financial Summary CSV` for collections, expenses, and balances.
![Step 2 screenshot: financial CSV export button.](manual_assets/screenshots/10b-reports-step-2.png)
3. Use `Security Audit CSV` for RFID and security review.
![Step 3 screenshot: security CSV export button.](manual_assets/screenshots/10b-reports-step-3.png)
4. Use `Rental Proceeds CSV` for rental totals by type.
![Step 4 screenshot: rental CSV export button.](manual_assets/screenshots/10b-reports-step-4.png)
5. Use `Audit Trail CSV` when the board needs a file of admin activity history.
![Step 5 screenshot: audit trail CSV export button.](manual_assets/screenshots/10b-reports-step-5.png)

### Expected Output

- the selected report file downloads
- posted member payments and operating entries are included in the correct export
- rental proceeds can be reviewed by type
- the monthly due shown in export follows the effective due schedule for the covered period

![Visual for the reports expected output.](manual_assets/screenshots/10c-reports-output.png)

## 12. Admin Center

Use Admin Center for admin-account creation, role control, admin RFID cards, and audit review.

![Figure 11. Admin Center with admin-account creation, RFID management, and audit tools.](manual_assets/screenshots/11-admin-center.png)

### Main Parts

- `Create Admin Account`
- `Admin Directory`
- `Admin RFID Cards`
- `Audit Trail`

### What Each Part Means

- `Create Admin Account`: creates a new dashboard user account and role.
- `Admin Directory`: lists current admin accounts already in the system.
- `Admin RFID Cards`: links RFID cards to admin accounts.
- `Audit Trail`: shows tracked admin and system actions for accountability.

### Audit Trail Export Meaning

The `Audit Trail CSV` is used when the HOA needs a file copy of admin activity.

It can contain actions such as:

- admin account creation
- record updates
- record deletions
- logins and logouts
- restore actions
- other tracked system changes

Use this export when you need:

- accountability for who changed a record
- a printable or shareable admin-activity log
- audit support for reporting, checking, or defense presentation

### Example

Example: `Superadmin Leo Ramos` creates a new approver account for `Carla Mendoza`

1. Enter `Carla Mendoza` in the full-name field.
![Step 1 screenshot: enter the full name.](manual_assets/screenshots/11c-admin-create-step-1.png)
2. Enter the username.
![Step 2 screenshot: enter the username.](manual_assets/screenshots/11c-admin-create-step-2.png)
3. Enter the password.
![Step 3 screenshot: enter the password.](manual_assets/screenshots/11c-admin-create-step-3.png)
4. Choose `Approver` as the role.
![Step 4 screenshot: choose the role.](manual_assets/screenshots/11c-admin-create-step-4.png)
5. Click `Create Admin`.
![Step 5 screenshot: click Create Admin.](manual_assets/screenshots/11c-admin-create-step-5.png)

### Expected Output

- the account appears in `Admin Directory`
- the new admin can sign in with the selected role permissions

![Visual for the admin-creation expected output.](manual_assets/screenshots/11b-admin-center-output.png)

### Admin RFID Example

1. Select `Carla Mendoza` in `Admin RFID Cards`.
![Step 1 screenshot: choose the admin account.](manual_assets/screenshots/11d-admin-rfid-step-1.png)
2. Use `Read UID From Local Reader`.
![Step 2 screenshot: use the read-UID button.](manual_assets/screenshots/11d-admin-rfid-step-2.png)
3. Tap the card.
![Step 3 screenshot: review the captured UID.](manual_assets/screenshots/11d-admin-rfid-step-3.png)
4. Click `Assign / Update RFID Card`.
![Step 4 screenshot: click Assign / Update RFID Card.](manual_assets/screenshots/11d-admin-rfid-step-4.png)

### Expected Output

- the UID is stored under the selected admin
- the admin RFID list refreshes with the new card

![Visual for the admin-RFID expected output.](manual_assets/screenshots/11b-admin-center-output.png)

## 13. Settings And Backups

Use Settings for system preferences, notifications, and backups.

![Figure 12. Settings section with system preferences, backups, and notifications.](manual_assets/screenshots/12-settings-backups.png)

### Main Parts

- general settings
- security and backup settings
- notification preferences
- backup list

### What Each Part Means

- `General settings`: stores HOA-wide preferences such as name and fiscal-year settings.
- `Security and backup settings`: stores backup timing, retention, and related protection settings.
- `Notification preferences`: turns dashboard reminder categories on or off.
- `Backup list`: shows created backup files that can be downloaded or restored.

### Example

Example: create a backup before the office starts the monthly records cleanup

1. Review the scheduled backup time.
![Step 1 screenshot: review the backup time.](manual_assets/screenshots/12c-backup-step-1.png)
2. Review the retention setting.
![Step 2 screenshot: review the retention setting.](manual_assets/screenshots/12c-backup-step-2.png)
3. Click `Create Backup Now`.
![Step 3 screenshot: click Create Backup Now.](manual_assets/screenshots/12c-backup-step-3.png)
4. Review the new backup entry in the list.
![Step 4 screenshot: the new backup appears in the list.](manual_assets/screenshots/12c-backup-step-4.png)
5. Confirm the success status message.
![Step 5 screenshot: settings status confirms the backup.](manual_assets/screenshots/12c-backup-step-5.png)

### Expected Output

- a new backup entry appears in the backup list
- the backup can be downloaded later

![Visual for the backup expected output.](manual_assets/screenshots/12b-settings-output.png)

## 14. Everyday Example Workflows

### Workflow A: Add A New Homeowner And Set Up RFID

Scenario: `Maria Santos` has just acquired `Bamboo Street Blk 2 Lot 3` and needs both a member record and RFID card.

1. In `Members`, fill in the new member form for `Maria Santos`.
![Workflow A, Step 1 screenshot: member name fields.](manual_assets/screenshots/14a-workflow-a-step-1.png)
2. Save the member and confirm that the new record appears in the directory.
![Workflow A, Step 2 screenshot: member saved in the directory.](manual_assets/screenshots/14a-workflow-a-step-2.png)
3. Open `RFID Card Enrollment` and set the target type for a homeowner or member card.
![Workflow A, Step 3 screenshot: choose the RFID target.](manual_assets/screenshots/14a-workflow-a-step-3.png)
4. Start the card-capture step for `Maria Santos`.
![Workflow A, Step 4 screenshot: start capture.](manual_assets/screenshots/14a-workflow-a-step-4.png)
5. Review the captured UID after the card is tapped on the reader.
![Workflow A, Step 5 screenshot: captured UID ready for assignment.](manual_assets/screenshots/14a-workflow-a-step-5.png)
6. Click `Assign Card` to finish linking the RFID card to `Maria Santos`.
![Workflow A, Step 6 screenshot: assign the captured card.](manual_assets/screenshots/14a-workflow-a-step-6.png)

Expected output:

- the member record exists
- the card is linked
- future RFID scans identify that member

![Visual for Workflow A expected output.](manual_assets/screenshots/06b-rfid-enrollment-output.png)

### Workflow B: Post A Monthly Payment

Scenario: `Maria Santos` visits the office and pays `Php 2,000` toward current dues.

1. Open `Financial` and confirm the active due rate in `Monthly Due Schedule`.
![Workflow B, Step 1 screenshot: active monthly due.](manual_assets/screenshots/05c-post-payment-step-1.png)
2. In `Post Payment`, select `Maria Santos`.
![Workflow B, Step 2 screenshot: choose the member.](manual_assets/screenshots/05c-post-payment-step-2.png)
3. Enter `Php 2,000` in the payment amount field.
![Workflow B, Step 3 screenshot: enter the payment amount.](manual_assets/screenshots/05c-post-payment-step-3.png)
4. Keep the payment scope and coverage set to the correct dues option.
![Workflow B, Step 4 screenshot: choose scope and coverage.](manual_assets/screenshots/05c-post-payment-step-4.png)
5. Add the payment method and reference number if available.
![Workflow B, Step 5 screenshot: review method and reference.](manual_assets/screenshots/05c-post-payment-step-5.png)
6. Click `Post Payment`.
![Workflow B, Step 6 screenshot: click Post Payment.](manual_assets/screenshots/05c-post-payment-step-6.png)
7. Review the refreshed standing and ledger after the payment is saved.
![Workflow B, Step 7 screenshot: review the refreshed standing.](manual_assets/screenshots/05c-post-payment-step-7.png)

Expected output:

- the ledger recalculates
- arrears, open credit, and standing update automatically

![Visual for Workflow B expected output.](manual_assets/screenshots/05d-post-payment-output.png)

### Workflow C: Process A Work Permit Package

Scenario: `Maria Santos` applies for a canopy project and submits `Work Permit`, `ConsBond Form`, and `Gate Pass` under reference `20263-001`.

1. Upload or generate the `Work Permit`, `ConsBond Form`, and `Gate Pass`.
![Workflow C, Step 1 screenshot: uploaded permit forms.](manual_assets/screenshots/14c-workflow-c-step-1.png)
2. Confirm they share one package reference such as `20263-001`.
![Workflow C, Step 2 screenshot: shared package reference.](manual_assets/screenshots/14c-workflow-c-step-2.png)
3. In `Permit Monitoring`, select the package to process.
![Workflow C, Step 3 screenshot: select the permit package.](manual_assets/screenshots/14c-workflow-c-step-3.png)
4. In `Work Permit Review`, check the requirements and save the review.
![Workflow C, Step 4 screenshot: save the work permit review.](manual_assets/screenshots/14c-workflow-c-step-4.png)
5. In `Construction Bond`, enter the construction bond and admin fee, then save.
![Workflow C, Step 5 screenshot: enter the construction bond and admin fee.](manual_assets/screenshots/14c-workflow-c-step-5.png)
6. Open the ready permit package in `Approvals`.
![Workflow C, Step 6 screenshot: approval card in the queue.](manual_assets/screenshots/14c-workflow-c-step-6.png)
7. Approve the permit package from the approval queue.
![Workflow C, Step 7 screenshot: approve the permit package.](manual_assets/screenshots/14c-workflow-c-step-7.png)

Expected output:

- the package becomes approval-ready only when all rules are satisfied
- the permit-related fees appear in Transactions

![Visual for Workflow C expected output.](manual_assets/screenshots/07b-documents-output.png)

### Workflow D: Handle A Rental Request

Scenario: `Ana Rivera` requests the clubhouse for a birthday celebration from `1:00 PM` to `7:00 PM`.

1. Choose the correct rental type, in this case `Clubhouse`.
![Workflow D, Step 1 screenshot: choose the rental type.](manual_assets/screenshots/05g-rental-step-1.png)
2. Enter the member ID for the rental request.
![Workflow D, Step 2 screenshot: enter the member ID.](manual_assets/screenshots/05g-rental-step-2.png)
3. Choose the reservation term that applies to the rental.
![Workflow D, Step 3 screenshot: choose the rental term.](manual_assets/screenshots/05g-rental-step-3.png)
4. Enter the reservation date and time.
![Workflow D, Step 4 screenshot: enter the reservation date and time.](manual_assets/screenshots/05g-rental-step-4.png)
5. Add notes for the rental request.
![Workflow D, Step 5 screenshot: enter notes.](manual_assets/screenshots/05g-rental-step-5.png)
6. Click `Create Rental Order`.
![Workflow D, Step 6 screenshot: click Create Rental Order.](manual_assets/screenshots/05g-rental-step-6.png)
7. Review the saved rental order in the list.
![Workflow D, Step 7 screenshot: review the saved rental order.](manual_assets/screenshots/05g-rental-step-7.png)

Expected output:

- the rate follows HOA rules automatically
- required form checks run when applicable

![Visual for Workflow D expected output.](manual_assets/screenshots/05g-rental-output.png)

## 15. Troubleshooting

### I Logged In But Some Tabs Are Missing

Cause:

- the account role does not have access to those sections

What to do:

1. Check the current role.
2. Ask a superadmin to review the account if the role is wrong.

### A Member Looks Dormant

Cause:

- the member has had dues running but has no posted payment at all

What to do:

1. Open `Financial`.
2. Review the member standing list.
3. Post the member payment if one was received but not encoded.

### I Cannot Approve A Work Permit

Possible causes:

- Work Permit, ConsBond Form, and Gate Pass are incomplete
- the reference numbers do not match
- permit processing was not saved
- construction bond or admin fee was not recorded

### RFID Reader Does Not React In The Dashboard

What to check:

1. confirm the local reader is connected
2. use `Test Local Reader`
3. make sure the dashboard is running on the same machine as the reader when local-reader mode is used

## 16. Why RFID Is Used In This Application

RFID is used because it reduces manual work and improves traceability.

![RFID benefits diagram showing what the app records and why each scan improves HOA operations.](manual_assets/screenshots/06h-rfid-benefits-diagram.png)

### Reason 1: Faster Identity Capture

- staff do not need to type names for every scan-based workflow

### Reason 2: Better Time-Stamped Records

- access and attendance logs are recorded with exact timestamps

### Reason 3: Better Traceability

- one UID can be tied directly to a member or admin account

### Reason 4: Fewer Manual Encoding Errors

- repeated card-based workflows are more consistent than manual entry

### Reason 5: Better Operational Control

- the same dashboard can use RFID for enrollment, access events, meeting attendance, and admin card management

## 17. Good Operating Practice

- keep the monthly due schedule updated before posting payments
- make sure permit-package reference numbers match across Work Permit, ConsBond Form, and Gate Pass
- remember that construction bond is held, while the admin fee is income
- post permit-related construction bond and admin fee correctly
- use Member ID when uploading member-bound forms
- review `Dormant`, `Good Standing`, and `Delinquent` members regularly
- test the RFID reader before a live meeting or security workflow
- create backups before major maintenance

## 18. Closing Note

This manual reflects the current HOA Manager build and its latest workflow changes.
If the dashboard is updated again, the screenshots, examples, and expected outputs in this guide should be refreshed to keep the manual aligned with the live system.
