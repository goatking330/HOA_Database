# WEB-BASED DATABASE MANAGEMENT SYSTEM FOR NAVONA MATINA HOMEOWNERS ASSOCIATION WITH RFID INTEGRATION

An Undergraduate Thesis  
Presented to the Computer Engineering Department  
School of Engineering and Architecture  
Ateneo de Davao University  
Davao City

In Partial Fulfillment of the Requirements for the Degree of  
Bachelor of Science in Computer Engineering

Olann S. Barrios

April 2026

---

## APPROVAL SHEET

This thesis entitled **Web-Based Database Management System for Navona Matina Homeowners Association with RFID Integration**, prepared and submitted by **Olann S. Barrios**, in partial fulfillment of the requirements for the degree of **Bachelor of Science in Computer Engineering**, has been examined and is recommended for acceptance and approval for final defense.

Adviser: `[[Insert Adviser Name]]`  
Panel Chair: `[[Insert Panel Chair Name]]`  
Panel Member: `[[Insert Panel Member Name]]`  
Panel Member: `[[Insert Panel Member Name]]`

Date of Final Defense: `[[Insert Final Defense Date]]`

---

## ABSTRACT

Homeowners associations commonly rely on paper forms, spreadsheets, and manual logs to manage resident records, financial collections, permits, and security activities. This fragmented setup often causes duplicate encoding, slow document retrieval, limited auditability, and weak coordination between administrative and security processes. In response to these issues, this study aimed to develop a web-based database management system with RFID integration for Navona Matina Homeowners Association.

The study employed a developmental software methodology focused on requirements analysis, database design, interface development, RFID integration, output generation, and functional testing. The resulting system was implemented as a Flask-based web application with a browser dashboard, SQLite as the default database with optional MySQL support, and Windows-based USB RFID reader integration for card enrollment, gate access logging, and meeting attendance. The developed application includes role-based administrator access, member profiling, dues management, contribution posting, transaction recording, payment plans, rental handling, document upload, HOA form generation, approval workflows, permit package tracking, report export, audit logging, and database backup features.

Results from the implemented system and available operational dataset show that the application is capable of storing and retrieving member, RFID, document, finance, and security records through an integrated dashboard. The working database contains operational sample records for members, RFID cards, documents, approvals, contributions, meeting attendance, transactions, and audit logs, while the generated outputs demonstrate functional support for permits, forms, exports, and backups. These findings indicate that the system is able to support the core administrative and security workflows of the association.

The study concludes that the developed application is a practical and scalable digital solution for improving data organization, traceability, and operational accountability in HOA administration. Future enhancement may include resident self-service access, expanded analytics, mobile support, and broader field evaluation.

Keywords: homeowners association, database management system, RFID, web application, HOA records management, access logging

---

## ACKNOWLEDGEMENT

The researcher expresses sincere gratitude to the people and institutions who contributed to the completion of this study.

Special thanks are extended to `[[Insert Adviser Name]]` for the guidance, corrections, and academic direction that helped shape this manuscript and the developed system. Appreciation is also given to the panel members, `[[Insert Panel Names]]`, for their comments and recommendations that improved the quality of the study.

The researcher also acknowledges the officers, staff, and stakeholders of `[[Insert Official HOA Name]]` for providing operational context, sample documents, workflow insight, and practical considerations that influenced the system design. Gratitude is likewise extended to the researcher's family, friends, and classmates for their patience, encouragement, and support throughout the development and writing process.

Above all, the researcher thanks God for strength, wisdom, and perseverance throughout the completion of this thesis.

---

## TABLE OF CONTENTS

Update page numbers after final formatting in Word or PDF.

1. INTRODUCTION  
1.1 Background of the Study  
1.2 Statement of the Problem  
1.3 Objectives of the Study  
1.4 Theoretical/Conceptual Framework  
1.5 Significance of the Study  
1.6 Scope and Limitation  
1.7 Definition of Terms  

2. REVIEW OF RELATED LITERATURE  
2.1 Theoretical Background  
2.2 Review of Related Studies  

3. METHODOLOGY  
3.1 System Methodology  
3.2 System Requirements  
3.2.1 System Perspective  
3.2.2 Description of the System  
3.2.3 User Classes and Characteristics  
3.2.4 Operating Environment  
3.2.5 Design and Implementation Constraints  
3.3 Work Breakdown Structure  

4. RESULTS AND DISCUSSION  
4.1 The Existing System  
4.1.1 Company Background  
4.1.2 Description of the System  
4.1.3 Inputs  
4.1.4 Processes  
4.1.5 Files  
4.1.6 Outputs  
4.1.7 Data Flow Diagram  
4.1.8 Problem Areas  
4.2 Proposed System  
4.2.1 System Overview  
4.2.2 System Objectives  
4.2.3 System Scope  
4.2.4 System Justification  
4.2.5 Data Flow Diagram  
4.3 Design  
4.3.2 Data Specifications  
4.3.3 Screen Specifications  
4.3.4 Report/Form Specifications  
4.3.6 Program Specifications  
4.4 Implementation  
4.4.1 System Coding  
4.4.2 System Testing  

5. CONCLUSION AND RECOMMENDATION  

BIBLIOGRAPHY  
APPENDICES  
CURRICULUM VITAE

---

## LIST OF FIGURES

Figure 1.1 Input-Process-Output Conceptual Framework  
Figure 3.1 High-Level System Perspective  
Figure 4.1 Existing Manual/Semi-Manual Workflow  
Figure 4.2 Proposed System Data Flow  
Figure 4.3 Actor and Use Case Summary  
Figure 4.4 Members Directory Screen  
Figure 4.5 Financial Operations Screen  
Figure 4.6 Security and RFID Screen  
Figure 4.7 Documents and Permit Processing Screen  
Figure 4.8 HOA Form Builder Screen  
Figure 4.9 Approvals Queue Screen  
Figure 4.10 Reports Center Screen  
Figure 4.11 Admin Center Screen  
Figure 4.12 Settings and Backups Screen  
Figure 4.13 Document Status Distribution  
Figure 4.14 Access Log Distribution  
Figure 4.15 Implementation Record Snapshot

---

## LIST OF TABLES

Table 1.1 Problem-Objective Alignment  
Table 3.1 User Classes and Characteristics  
Table 3.2 Operating Environment  
Table 3.3 Work Breakdown Structure  
Table 4.1 Existing System Inputs, Processes, Files, and Outputs  
Table 4.2 Core Functional Scope of the Proposed System  
Table 4.3 Major Database Tables and Purpose  
Table 4.4 Major File and Folder Layout  
Table 4.5 Screen Specifications  
Table 4.6 Report and Form Specifications  
Table 4.7 Program Modules and Responsibilities  
Table 4.8 Representative Test Cases  
Table 4.9 Demo Implementation Summary  
Table 4.10 Hardware Requirements  
Table 4.11 Software Requirements

---

## LIST OF EQUATIONS

No equation was required for the development-focused scope of this study.

---

# CHAPTER I
# INTRODUCTION

This chapter presents the background of the study, the central problem addressed by the research, the study objectives, the conceptual framework, the significance of the work, and the scope within which the developed system was designed and implemented.

## 1.1 Background of the Study

Efficient information management is essential in organizations that handle recurring records, payments, approvals, and security events. When these functions remain distributed across paper files, spreadsheets, isolated folders, and verbal coordination, operations become slower and more prone to inconsistencies. Data security, controlled access, and record reliability are particularly important in community organizations because these entities regularly process personal information, financial transactions, and access-related events [1].

Homeowners associations (HOAs) manage resident records, membership status, association dues, permits, rental requests, and community rules. Prior studies have shown that HOAs often encounter organizational and communication issues when information is fragmented and administrative processes are not supported by structured digital systems [2], [9], [10]. These limitations can reduce transparency, slow down service delivery, and make it difficult to track both financial and security-related activities.

Radio Frequency Identification (RFID) has been widely used to improve identification, access control, and record logging in academic, industrial, and institutional environments [3], [8], [14]-[16]. When RFID is integrated with a web-based database management system, it can support automated identity capture, reduce manual encoding, and create time-stamped logs that are easier to audit and review. For an HOA environment, this means that security events such as entry, exit, meeting attendance, and card assignment can be tied directly to the same member database used for document, finance, and administrative records.

The project used in this study is a working HOA management application developed in Python and Flask. It provides a browser-based dashboard for role-based administration, member profiling, finance operations, RFID-based attendance and access logging, document upload, HOA form generation, approvals, reports, audit trail review, and data backup. Unlike the earlier proposal version that assumed a Raspberry Pi-based setup, the implemented project uses a Windows-connected USB RFID reader and a web dashboard running on the same operational environment as the application. This distinction is important because the final thesis must describe the actual implemented system rather than the earlier conceptual hardware assumption.

The need for such a system is relevant in Davao City and similar communities where many associations still depend on manual or semi-manual procedures [5]. By transforming core HOA functions into a centralized digital platform, the proposed system aims to improve record accuracy, retrieval speed, process traceability, and operational security.

## 1.2 Statement of the Problem

Many HOA administrative tasks are still handled through disconnected processes such as printed forms, folder-based storage, spreadsheets, handwritten logs, and manual follow-ups. Under this arrangement, member information, finance records, security activity, and document files are often stored in separate locations, which makes retrieval slow and verification inconsistent. Tasks that should ideally support one another, such as checking whether a member is active, confirming a payment history, reviewing a submitted permit, and validating an RFID-linked security event, become dependent on manual comparison across several sources.

Access-related activities also become difficult to manage accurately when RFID card enrollment, gate logging, and meeting attendance are not tied to one unified database. In the same way, permit and document workflows become harder to audit when approvals, release requirements, and reference tracking are handled manually or across unrelated files. These conditions weaken accountability because records are not always time-stamped, easily searchable, or clearly attributable to a specific user action. The absence of strong role-based digital controls further increases the risk of unauthorized access to sensitive HOA information.

These operational weaknesses also affect the quality of decision-making inside the association. When records are delayed, incomplete, or difficult to verify, officers and staff may hesitate to act on pending permits, follow up on unsettled dues, or confirm whether a document package is already complete. Delays that begin as small filing issues can therefore grow into service bottlenecks, resident complaints, and uncertainty in administrative reporting. In practical terms, the problem is not only that records are stored in many places, but that the association loses time and confidence whenever it needs to rely on those records for actual decisions.

In response, this study asks: how can a web-based database management system with RFID integration be developed to improve record management, security workflow, and operational traceability for Navona Matina Homeowners Association?

## 1.3 Objectives of the Study

The general objective of the study is to develop a web-based database management system with RFID integration for Navona Matina Homeowners Association.

More specifically, the study aims to centralize homeowner, administrator, finance, document, approval, and security records into a single database-backed application. It also aims to implement role-based access for superadmin, staff, and approver accounts so that operational privileges are aligned with actual office responsibilities. Another objective is to integrate RFID-supported workflows for card enrollment, access logging, and meeting attendance in a way that directly connects these events to the member database. The study further seeks to support HOA operational processes such as member profiling, yearly dues setup, contribution posting, transaction recording, payment plans, and rental handling. It also intends to digitize document workflows through upload, HOA form generation, permit package tracking, approval actions, and permit delivery. Finally, the study aims to provide reporting, exports, audit trail history, and database backup functions that strengthen operational accountability.

These objectives were formulated so that the project would respond not only to isolated office tasks but also to the complete movement of information inside the association. The study therefore treats system development as an end-to-end administrative solution in which data entry, validation, approval, monitoring, and reporting all support one another. By framing the objectives this way, the thesis can evaluate the project as a software system for HOA operations rather than as a narrowly defined RFID or record-keeping prototype.

Table 1.1 summarizes the alignment between the identified problems and the system objectives.

| Problem Area | Corresponding Objective |
| --- | --- |
| Fragmented records | Centralize records into one system |
| Weak access traceability | Integrate RFID logging and attendance |
| Slow permit/document workflow | Digitize forms, approvals, and delivery |
| Limited reporting and accountability | Provide exports, audit trail, and backups |
| Weak access restriction | Enforce role-based administration |

## 1.4 Theoretical/Conceptual Framework

This study follows an Input-Process-Output (IPO) conceptual framework adapted to the actual implemented project.

In the input stage, the system receives administrator credentials, member profiles and status records, contribution and transaction entries, RFID scans from the connected reader, uploaded files, form-builder values, settings, policies, and approval remarks. These inputs represent the core operational information that the HOA office processes during routine administration.

In the process stage, the system performs authentication and role validation, data checking, record storage, RFID card assignment, event logging, financial computation, document routing, permit package checking, approval handling, report generation, audit recording, and backup creation. This stage is where the application transforms raw operational inputs into validated, connected, and traceable records that can support day-to-day decision making.

In the output stage, the system produces updated member, finance, and security records, time-stamped access and attendance logs, generated HOA PDF forms, approval history, delivery logs, reports, CSV or Excel exports, and backup files. These outputs show that the system is designed not only for storage but also for practical operational use, documentation, monitoring, and accountability.

Figure 1.1. Input-Process-Output Conceptual Framework

```text
INPUT
Admin credentials, member data, RFID scans, payments, documents, settings
        |
        v
PROCESS
Authentication -> Validation -> Database update -> Workflow rules
        |             |              |                 |
        |             |              |                 -> approvals / permit checks
        |             |              -> audit logging
        |             -> RFID mapping / finance computation
        -> dashboard services
        |
        v
OUTPUT
Dashboards, logs, generated forms, reports, exports, backups
```

The framework shows that the system is not limited to access control alone. Instead, RFID serves as one integrated input mechanism within a broader administrative platform for HOA operations.

From a data flow management perspective, Figure 1.1 explains the complete movement of information in the study at the conceptual level. The input layer gathers raw operational data such as user credentials, member details, RFID scans, payment entries, and uploaded documents. These inputs do not immediately become final records; instead, they first pass through the process layer where the system authenticates the user, validates the submitted values, applies workflow rules, and determines how the information should be stored, updated, or routed to the next step.

The process layer is the most important part of the framework because it converts unstructured office activity into controlled digital records. For example, an RFID scan may trigger card mapping or attendance logging, a financial entry may update contribution history and standing, and a document submission may be routed into approval processing with corresponding audit entries. The output layer then produces visible and actionable results such as updated dashboards, searchable logs, generated HOA forms, reports, exports, and backup files. In this way, Figure 1.1 shows that the system manages data not as isolated entries but as a continuous cycle of capture, validation, storage, processing, and output generation.

## 1.5 Significance of the Study

This study is significant to the homeowners association because it offers a practical system for organizing resident records, tracking transactions, managing forms, and improving the traceability of administrative work. By using a centralized database, the association can reduce duplicate entry, scattered files, and unnecessary delays in retrieving information.

The study is also significant to HOA administrators and staff because the system provides faster access to records, guided workflows, role-based controls, and more reliable logs for finance, documents, and security. These functions can reduce manual workload, improve coordination between office tasks, and support more informed day-to-day decision making.

For security and compliance operations, the inclusion of RFID integration creates time-stamped and searchable logs for access events and meeting attendance. At the same time, document approvals and permit package rules become easier to verify because related records can be checked within one dashboard instead of being traced manually across separate files.

Although the current build is primarily admin-facing, residents and other stakeholders can still benefit indirectly from faster service, clearer tracking of forms and payments, and improved accountability in HOA operations. Future researchers and developers may also use the study as a local reference for community information systems that combine web-based databases, RFID workflows, document generation, and operational auditing within a single application.

The study is further significant in the context of software development because it demonstrates how a local administrative problem can be translated into an implementable, multi-module information system. In that sense, the research contributes not only a written analysis but also a concrete example of how design decisions, database structure, workflow rules, and interface choices can be organized into a deployable solution for a real community setting.

## 1.6 Scope and Limitation

The study covers the design, development, and documentation of a web-based HOA management application intended for the operational context of Navona Matina Homeowners Association in Davao City. Within this scope, the implemented system includes administrator authentication with role-based access for superadmin, staff, and approver accounts; member record management with status, contact, and house or unit details; financial tools for yearly dues setup, contribution posting, transaction recording, standing monitoring, payment plans, and rental-related entries; RFID-based card assignment, access logging, and meeting attendance; document upload, HOA form generation, approval routing, permit package validation, and permit delivery tracking; and support for reports, exports, audit history, settings, and database backup or restore functions.

The study is limited by several conditions that define the boundaries of the present implementation. The current local RFID reader integration is implemented for Windows and depends on a compatible USB HID reader connected to the same operating environment as the application. The system is focused on administrator-side operations and does not yet include a resident self-service portal or mobile application. The document generation module also depends on the HOA form templates currently available in the project. In addition, the study is based on the implemented application and demonstration data presently available in the workspace, while any formal user-acceptance evaluation results remain to be inserted separately if they were gathered outside the repository. Finally, the system is designed for a specific HOA context, so wider multi-HOA deployment may require additional configuration, policy adjustments, or infrastructure planning.

## 1.7 Definition of Terms

**Access Log** - A time-stamped record of member RFID entry or exit events captured by the system.

**Approval Workflow** - The process of reviewing pending documents and recording approval or rejection actions by authorized users.

**Audit Trail** - A record of system actions that captures who performed an operation, what changed, and when the change occurred.

**Database Management System (DBMS)** - Software used to store, organize, retrieve, and maintain structured data records.

**Flask** - The Python web framework used to implement the main application services and routes in this study.

**HOA Form Builder** - The module that fills existing HOA document templates and exports completed forms as PDF output.

**JWT Cookie Authentication** - The authentication approach used by the system to manage browser sessions through secure access and refresh tokens.

**MySQL** - An optional relational database engine supported by the system for deployments requiring a server-backed database.

**RFID (Radio Frequency Identification)** - A technology that uses radio waves to identify tagged objects or cards without direct physical contact.

**RFID Enrollment** - The process of capturing an RFID card UID and assigning it to a member or administrator in the system.

**SQLite** - The default embedded relational database used in the project during local operation and testing.

**Work Permit Package** - The grouped document set used by the HOA for permit processing, typically including work permit, construction bond form, and gate pass records under a shared reference.

---

# CHAPTER II
# REVIEW OF RELATED LITERATURE

This chapter reviews the theoretical and empirical literature related to database management systems, web-based administrative platforms, RFID-supported workflows, HOA operational challenges, and information security. It also identifies the research gap addressed by the present study.

## 2.1 Theoretical Background

The development of a web-based HOA management system with RFID integration is grounded in theories of database management, web-based information systems, RFID-supported identification, information security, and user-centered technology adoption. These theoretical perspectives explain why HOA operations benefit from centralized records, browser-accessible services, traceable identity capture, protected access, and interfaces that are aligned with actual office workflow. Taken together, they provide the conceptual basis for the present study's design choices and system architecture. [6], [11], [16]

Database management theory emphasizes that structured storage, normalization, controlled retrieval, and consistency checking improve the reliability of organizational records. In administrative environments, a DBMS reduces redundancy, supports more dependable querying, and allows related records to be checked together rather than in isolation. This is especially relevant in HOA operations because member information, financial records, document status, approvals, and security logs are operationally connected and should not remain scattered across separate files, ledgers, and folders. [6]

Web-based information system theory extends this foundation by making centralized records available through a shared browser interface and common application logic. In a browser/server model, updates can be standardized, access can be controlled according to user role, and different office functions can rely on the same underlying data source. This theoretical view supports the use of a unified dashboard in the present study rather than separate tools for membership, finance, document processing, and security-related tasks. [6], [7]

RFID theory supports rapid and low-friction identity capture in environments where repeated verification events occur. When RFID is connected to a database and application layer, the technology becomes more than a simple scanning tool because it can produce validated, time-stamped, and searchable records tied to specific users or activities. For the present study, this theoretical perspective is important because RFID is treated as one input mechanism within a broader administrative information system rather than as a stand-alone access device. [3], [8]

Information security theory is likewise central to the study because the digitization of HOA operations increases both efficiency and the responsibility to protect sensitive data. Concepts such as authentication, access control, auditability, and secure handling of identity-linked information are necessary in systems that manage personally identifiable information, payment records, documents, and RFID-based events. The system's use of role-based accounts, password protection, tokenized sessions, audit trails, and controlled workflow handling is consistent with this security-oriented perspective. [11]-[15]

Finally, user-centered adoption theory helps explain why digital systems succeed or fail in community-based administrative settings. A system may be technically capable yet still underused if it is difficult to access, hard to learn, or poorly aligned with actual office practice. In local administrative work, convenience of retrieval, clarity of presentation, and ease of operation strongly influence whether a system becomes part of routine workflow. This is especially relevant to HOA offices, where users may prioritize direct and understandable tools over technically complex ones. [7], [16]

## 2.2 Review of Related Studies

### 2.2.1 Community Database Management Systems for Residential Administration

Ma described a residential property management information system built on a browser/server architecture and showed that centralized data structures, responsive interfaces, and role-aware access can improve efficiency in residential administration. The study is relevant to the present research because it demonstrates that community-oriented operations become more manageable when data is stored in one system and processed through a shared interface rather than through fragmented files and manual coordination. [6]

Alinea, Escolano, and Magallon developed a mobile-based household profiling system for a barangay in Quezon and emphasized the operational value of digital profiling, usability, portability, and maintainability in local administrative work. Although the platform in their study differs from the HOA setting of the present research, the work remains relevant because it shows that localized record systems can improve retrieval, organization, and day-to-day transaction support when the technology is designed around the real workflow of community users. [7]

Taken together, these studies show that community administration benefits from structured profiling, centralized storage, and accessible interfaces. At the same time, the reviewed works remain limited in scope because they do not combine profiling with broader HOA processes such as finance monitoring, document routing, approval workflows, RFID-supported traceability, and export-oriented reporting. This limitation supports the need for the present study's more integrated system approach. [6], [7]

### 2.2.2 RFID Integration with Database and Web-Based Systems

Salih et al. and Hameed et al. demonstrated that RFID can improve identity capture, attendance monitoring, and record maintenance when it is connected to a backend database and application layer. Their studies suggest that RFID becomes most useful when scan events are not merely read in isolation but are converted into stored, searchable, and retrievable records that can support administrative verification and workflow tracking. This finding directly supports the present study's use of RFID for card enrollment, access logging, and meeting attendance. [3], [8]

Related work on RFID-assisted monitoring and data visualization also indicates that captured events become more valuable when they are transformed into outputs that administrators can interpret and act upon. In environments where movement, participation, or compliance must be monitored, the usefulness of RFID depends not only on reading a tag or card but also on linking that event to a broader information system that can organize and present the resulting data meaningfully. This reinforces the present study's emphasis on traceable logs, dashboards, and reportable outputs instead of isolated RFID capture alone. [4], [8]

At the same time, RFID literature consistently warns that convenience must be balanced with security. Risks such as interception, spoofing, cloning, and weak protocol implementation can undermine trust in RFID-enabled systems if enrollment, authentication, and record validation are poorly controlled. These concerns are directly relevant to the present study because RFID is used not only for convenience but also for security-related identification and administrative logging. [13]-[15]

Overall, the RFID literature supports the position that RFID should be implemented as part of a complete system architecture that includes storage, validation, access control, and traceability. This is consistent with the present study's decision to integrate RFID functionality into the same platform used for member records, administrative workflows, and operational reporting. [3], [8], [13]-[15]

### 2.2.3 HOA Management Challenges and Community Governance

Clarke and Freedman, Szczepanska, and Wang discussed the realities of HOA governance, including management structure, resident coordination, decision-making, and the organizational effects of how associations operate. These studies show that HOA administration is not merely a clerical activity but a coordination-heavy process in which transparency, responsiveness, and consistency depend heavily on how information is collected, reviewed, and acted upon. [2], [9], [10]

The reviewed HOA literature further suggests that governance effectiveness is weakened when records are fragmented, verification is slow, and operational decisions depend too heavily on manual follow-up. In such conditions, the association may struggle to manage obligations, process requests efficiently, or maintain confidence in the status of documents, financial standing, and compliance-related actions. This is important to the present study because the problem being addressed is organizational as much as it is technical. [2], [9], [10]

These findings are relevant to the present research because the proposed system is intended to support accountability in decisions involving permits, payments, security events, and administrative approvals. By integrating records, logs, and histories into one environment, the study responds to governance-oriented issues identified in HOA literature and positions the software as a tool for both record management and operational coordination. [2], [9], [10]

### 2.2.4 Document Management, Reporting, and System Usability in Administrative Platforms

Studies on community information systems also highlight the importance of operational outputs such as reports, searchable records, and structured documents. Centralized systems become more valuable when they not only store data but also transform it into forms that support actual office action, monitoring, and decision-making. In local administrative environments, the usefulness of a system is often measured by how effectively it can turn stored information into practical outputs for verification, compliance, and service delivery. [6], [16]

Related work on monitoring and data visualization further suggests that operational data should be presented in formats that improve interpretation and oversight. When captured events and stored records are translated into summaries, charts, or protocol-supporting outputs, administrators are better able to identify trends, track completion, and respond to issues requiring attention. This perspective is relevant to the present study's use of charts, exports, generated forms, and status-driven records within the dashboard. [4], [6]

Usability-oriented studies likewise show that a system's success depends not only on what it stores but also on how understandable and accessible it is to actual users. Local administrative personnel benefit from platforms that reduce repeated searching, minimize duplication, and support retrieval through clear workflows. This is relevant to the present study because the developed system includes document handling, form generation, approval routing, and reporting functions that are intended to be used regularly rather than treated as occasional technical features. [7], [16]

The relevance of this literature to the present study lies in the fact that HOA administration depends heavily on forms, status monitoring, and procedural follow-through. A system that only stores records but cannot generate usable outputs would still leave much of the office workload unresolved. The present study therefore extends the literature by combining storage, form generation, reporting, and export functions into one operational platform designed for everyday administrative use. [6], [7], [16]

### 2.2.5 Data Privacy and Cybersecurity in Community Information Systems

Anandaraj and Sree emphasized that data privacy risks are not limited to large cloud platforms because the same principles of access control, secure handling, auditability, and privacy-aware design apply to smaller digital systems that store sensitive information. Bayobo et al. likewise showed that local organizations in the Philippines can be vulnerable to cybersecurity risk when technical controls and user awareness are weak. These insights are important because the digital transformation of administrative work must be accompanied by responsible data handling and system protection. [11], [12]

RFID security literature adds a more specific layer to these concerns by showing that identity-linked systems are exposed to technical and privacy risks when readers, tags, and backend processes are not protected adequately. In systems where RFID events may influence access, attendance, or administrative verification, weak controls can compromise both operational trust and data reliability. This makes security a necessary design consideration rather than a secondary technical concern. [13]-[15]

For the present study, these findings justify the use of role-based access, secure account handling, controlled RFID assignment, audit logging, and deployment hardening. They also reinforce the view that security must be treated as a design principle of the system from the beginning of development rather than as an optional add-on after implementation. [11]-[15]

### 2.2.6 Synthesis of the Literature and Research Gap

The reviewed literature collectively shows that centralized databases improve operational consistency, web-based systems improve accessibility and workflow standardization, RFID improves traceability when integrated with backend logic, and security literature emphasizes the need for controlled access and auditability. The reviewed HOA studies further show that governance effectiveness is closely tied to how information is collected, verified, and acted upon in day-to-day administration. These combined insights provide a strong foundation for the design direction of the present study. [2], [3], [6], [8], [9]-[15]

However, most existing works emphasize only one or two problem areas at a time, such as household profiling, attendance monitoring, access control, or general property management. Few studies present a localized administrative platform that combines member profiling, finance management, document workflows, approval routing, RFID-based event handling, reports, and backups in one implemented system tailored to HOA operations. This gap is important because real HOA administration requires these processes to interact rather than operate independently. [6], [7], [8], [9], [10]

This gap is especially relevant for software-development research because many local studies remain focused on conceptual design or narrow module implementation. The present study addresses that gap by documenting an integrated HOA platform supported by working code, database structures, generated forms, exports, visual dashboards, and RFID-linked workflows. In this way, the thesis contributes not only a conceptual proposal but also a defendable software artifact grounded in actual system operation and aligned with the expectations of a software-development final defense. [3], [6]-[8], [11], [16]

---

# CHAPTER III
# METHODOLOGY

This chapter presents the developmental approach used in the study, the system requirements considered during implementation, and the work breakdown structure followed in transforming the proposal into a functioning software system.

## 3.1 System Methodology

This study used a developmental research approach centered on iterative system design and implementation. The method was appropriate because the primary output of the study is not only analysis but a working software artifact designed to solve identified operational problems.

The development process began with requirements gathering and workflow analysis. Existing HOA processes were reviewed using the operational needs reflected in the project files, document templates, dashboard manual, and permit or finance workflows. This phase focused on understanding how membership handling, approvals, security logging, forms, and reporting requirements interact in a realistic HOA office setting.

After gathering the requirements, the study proceeded to database and rule design. The data model was structured to support member records, administrators, RFID cards, documents, approvals, transactions, contributions, settings, backups, and audit logs. During this phase, business rules were also identified for yearly dues, payment standing, permit package requirements, and role-based access so that the software would reflect the intended administrative policies of the association.

The next phase involved interface and service development. A web dashboard was implemented to provide browser-based access to the system modules, while backend routes and helper functions were created for CRUD operations, reporting, exports, and workflow handling. RFID integration followed, with a local reader module added for Windows-based operation so that scanned card UIDs could be assigned to members or administrators and recorded as attendance or security access events.

The document and output generation phase connected HOA form templates to export logic so that the system could fill and generate HOA forms in PDF format. Reporting and spreadsheet export functions were also added during this stage to support operational outputs. Finally, the system underwent testing and refinement. The application was checked for functional flow, record consistency, route behavior, workflow validation, and output generation, and the observed gaps were addressed until the modules operated together within the current project build.

This methodological flow is consistent with the software-development direction of the study because each phase produced an observable artifact that informed the next stage of work. Requirements analysis shaped the schema, the schema supported route and interface development, the interface exposed gaps that required refinement in logic and validation, and testing provided evidence that the resulting modules could operate together in a usable form. In this way, the methodology did not treat documentation as separate from development; rather, documentation emerged from the actual design and implementation process carried out in the project.

## 3.2 System Requirements

### 3.2.1 System Perspective

The developed application is an integrated HOA operations platform. It is not a stand-alone RFID tool, not a finance-only ledger, and not only a document archive. It combines these functions into one browser-accessible administrative system.

Figure 3.1. High-Level System Perspective

```text
Users
Superadmin / Staff / Approver
        |
        v
Browser Dashboard
HTML + CSS + JavaScript interface
        |
        v
Flask Application Services
Auth | Members | Finance | RFID | Documents | Approvals | Reports | Settings
        |
        v
Data and Output Layer
SQLite/MySQL database | Uploaded files | Generated PDFs | Excel exports | Backups
        ^
        |
Connected USB RFID Reader
```

The system perspective shown above clarifies that the application operates through an interaction between users, browser interfaces, backend logic, persistent storage, and external RFID input. This arrangement is important because it demonstrates that the project is not limited to simple file storage or single-form automation. Instead, it is structured as a service-oriented administrative platform in which multiple workflows rely on one shared database and one unified interface.

Figure 3.1 may also be interpreted as the architectural view of data flow management in the system. Human users such as the superadmin, staff, and approver initiate most administrative transactions through the browser dashboard, while the RFID reader provides automated identity-related input from the physical environment. Both sources of input are directed into the same application layer, which means that manually entered data and machine-captured data are processed under one set of rules rather than under disconnected procedures.

The figure further shows that the Flask application layer acts as the central controller of data movement. It receives requests, routes them to the appropriate module, applies business logic, and writes validated results into the database or output storage. From the database layer, information can then be reused to produce PDFs, spreadsheet exports, uploaded file references, and backup copies. This is important in the defense context because the figure demonstrates that the project uses a centralized and disciplined data flow design in which one source of stored truth supports multiple outputs without unnecessary duplication.

### 3.2.2 Description of the System

The system is a Flask web application whose backend logic is concentrated in `app.py`, while database connection handling is abstracted in `db.py`. HOA-specific form definitions and operational constants are defined in `hoa_form_config.py`, and the local RFID reader support is implemented in `rfid_reader.py`.

Its main functions include authentication and role control, member record management, financial posting and transaction monitoring, RFID card assignment and scan processing, meeting attendance and security log recording, document upload and form generation, approval routing and history, and reporting, audit review, and backup management. These features were designed to work together so that each major HOA process contributes to a common operational dataset rather than being handled in separate and unrelated systems.

### 3.2.3 User Classes and Characteristics

Table 3.1 shows the user classes of the system.

| User Class | Characteristics | Main Permissions |
| --- | --- | --- |
| Superadmin | Primary system administrator with highest authority | Full access to dashboard, settings, admin center, RFID admin cards, backups, audit tools |
| Staff | Operational office user handling day-to-day HOA work | Member, finance, security, document, approval, report, and settings access based on workflow |
| Approver | Review-focused user for document decisions | Dashboard, documents, approvals, and limited settings access |

The user classes reflect the real need for division of responsibility inside an HOA office. Not every user should be able to change settings, create accounts, or restore backups, and not every user requires access to all transaction records. By distinguishing superadmin, staff, and approver roles, the system supports both accountability and usability because users see functions that match the nature of their work.

### 3.2.4 Operating Environment

Table 3.2 summarizes the operating environment of the current implementation.

| Component | Current Implementation |
| --- | --- |
| Application type | Web-based local or LAN-accessible dashboard |
| Backend | Python Flask |
| Frontend | HTML, CSS, JavaScript, Tailwind CSS, Chart.js |
| Default database | SQLite |
| Optional database | MySQL |
| RFID environment | Windows-compatible local USB HID reader |
| Document generation | PyMuPDF, ReportLab, Pillow |
| Export support | CSV and Excel output |
| File storage | Local file system folders for uploads, exports, logs, backups |

The operating environment also shows that the project was designed for practical deployment under modest technical conditions. The system can run in a local workstation or controlled LAN setup without requiring highly specialized infrastructure, which makes it more realistic for small office environments that need manageable cost, straightforward maintenance, and gradual digital transition.

### 3.2.5 Design and Implementation Constraints

The system was developed under several design and implementation constraints. Local RFID reader support is Windows-specific in the present implementation, which means that the full RFID-assisted workflow depends on a compatible operating environment. Core document generation also depends on the HOA template files currently available in the project, so changes in official form design would require corresponding updates in the export logic. Deployment quality depends on correct environment configuration, especially for email settings, secure cookies, database engine selection, and RFID-related parameters. The system is likewise designed around current HOA operational workflows, so future policy changes may require updates in the application rules. `[[Insert external validation and field deployment limitations here if your adviser requires a separate subsection on evaluation respondents or trial duration]]`.

## 3.3 Work Breakdown Structure

Table 3.3 presents the work breakdown structure used for the project.

| WBS Code | Activity | Output |
| --- | --- | --- |
| 1.0 | Requirements gathering | Workflow notes, feature scope, module list |
| 2.0 | Database and schema design | Table definitions, indexes, relationships |
| 3.0 | Authentication and admin module | Login, roles, token handling, admin controls |
| 4.0 | Member and finance modules | Member records, contributions, transactions, standing |
| 5.0 | RFID and security module | Card assignment, access logs, attendance |
| 6.0 | Documents and approvals module | Upload, form generation, permit checks, approval flow |
| 7.0 | Reports and backup module | Reports, exports, settings, backups |
| 8.0 | Testing and refinement | Test cases, fixes, final working build |
| 9.0 | Documentation | Manual, screenshots, thesis manuscript |

The work breakdown structure shows that the project progressed from analysis to implementation in a deliberate sequence rather than through isolated coding activity. It also highlights that documentation, testing, and operational outputs were treated as essential deliverables of the study. This is important for the final defense because it demonstrates that the project was managed as a complete software-development effort with technical, functional, and documentary outputs.

---

# CHAPTER IV
# RESULTS AND DISCUSSION

This chapter presents the analysis of the existing operational condition, the structure of the proposed system, and the findings derived from design, implementation, and testing. It also discusses how the available system outputs and implementation artifacts support the readiness of the project for final defense.

## 4.1 The Existing System

### 4.1.1 Company Background

`[[Insert the official legal name, address, and short institutional background of the HOA here.]]`

For the purpose of this draft, the study refers to the operational context as **Navona Matina Homeowners Association**, a residential HOA responsible for maintaining member information, community dues, access-related records, HOA permits, and shared-facility processes. The association uses standardized forms for work permits, construction bond applications, gate passes, complaint handling, and rental-related transactions, indicating the need for structured document control in daily operations.

### 4.1.2 Description of the System

Before the proposed system, the operational condition addressed by this study may be described as manual or semi-manual. Records are typically spread across printed forms, spreadsheet files, PDF templates, and separate logs handled by different staff or officers. Security and administrative records are not naturally linked, so access events, payment updates, and document approvals require manual follow-up.

In such an environment, each office task may be completed individually, yet the overall workflow remains fragmented. A member profile might be updated in one file while payment details are recorded elsewhere and permit requirements are checked through another folder or printed reference. Because these records do not automatically validate one another, even simple verification requests can consume significant staff time.

### 4.1.3 Inputs

The existing setup commonly receives printed or scanned homeowner forms, manual member profile entries, payment details recorded from receipts or ledger notes, gate or attendance information written in logbooks, and approval remarks given verbally or through separate files. Because these inputs do not automatically flow into one system, the HOA office must spend additional time organizing and rechecking them before they can be used for reporting or verification.

### 4.1.4 Processes

The existing processes are characterized by separate encoding and verification steps. Staff receive forms, encode details into spreadsheets or folders, check paper attachments, record finance entries separately, and consult security or approver personnel through follow-up messages or manual cross-checking.

This kind of process often depends on staff memory, file naming discipline, and informal communication between personnel. As a result, the consistency of the workflow can vary from one transaction to another, especially during periods of high office activity. When the process depends too heavily on manual coordination, institutional knowledge stays with individuals rather than with the system itself.

### 4.1.5 Files

The existing record environment usually involves printed HOA forms, scanned PDF files, spreadsheet ledgers, folder-based member documents, and separate security or attendance logs. Although these files may each serve a purpose, they do not naturally provide a reliable way to connect one transaction or event to another related record without manual effort.

### 4.1.6 Outputs

Typical outputs of the existing setup include printed or saved permits, manual transaction summaries, member lists, approval notes, and security or attendance records compiled after the fact. These outputs are often usable for immediate office needs, but they are less efficient for long-term monitoring, auditing, and trend analysis because they are not generated from one integrated source of truth.

### 4.1.7 Data Flow Diagram

Figure 4.1. Existing Manual or Semi-Manual Workflow

```text
Residents / Contractors / HOA Officers
            |
            v
      Paper Forms / Requests
            |
            v
        HOA Staff Encoding
            |
   -----------------------------
   |            |              |
   v            v              v
Spreadsheet   Paper Files   Manual Logs
   |            |              |
   --------------              |
          |                    |
          v                    v
   Manual Verification and Follow-Up
                  |
                  v
         Reports / Permits / Status Updates
```

The existing data flow illustrates that information passes through several manual checkpoints before it becomes usable output. Because each branch of the workflow maintains its own file or log source, the final report or permit result depends on repeated human verification. This explains why the current arrangement is vulnerable to delay, duplication, and incomplete traceability.

Figure 4.1 can be explained as a fragmented data flow model in which one request is repeatedly broken apart and reassembled. A request begins with residents, contractors, or HOA officers and is first received as a paper form or manual request. After that, the data is encoded by HOA staff, but instead of moving into a unified system, it is distributed into separate repositories such as spreadsheets, paper files, and manual logs. Each repository captures only part of the transaction, so none of them alone can provide a complete picture of the request.

The lower part of the figure shows the major weakness of the existing setup: manual verification and follow-up occur only after information has already been scattered. At this stage, staff must reconcile values across several sources before they can produce permits, summaries, or status updates. This means that the data flow is not only slow but also highly dependent on staff memory, filing discipline, and repeated checking. In data flow management terms, Figure 4.1 shows a branching process with weak reintegration controls, which explains the risks of delay, inconsistency, and weak auditability in the existing system.

### 4.1.8 Problem Areas

The analysis of the existing setup reveals several problem areas. Duplicate entry occurs because one transaction or request can affect several files at once. Data retrieval is slow because records are distributed across multiple storage formats. Approval and compliance checking are difficult because related permit documents are not grouped automatically, while security logs and member records are not inherently linked. Auditability is also weak because changes are not consistently time-stamped or tied to a specific system user. In the same way, backup discipline depends heavily on manual staff practice, which makes long-term record protection less dependable.

Taken together, these weaknesses create an administrative environment where staff effort is spent more on locating and reconciling records than on completing services efficiently. The effect is not merely technical inconvenience. It can influence how quickly permits move, how confidently transactions are verified, and how well the association can respond to requests for historical information or operational accountability.

Table 4.1 summarizes the existing system condition.

| Area | Existing Condition |
| --- | --- |
| Inputs | Paper forms, spreadsheets, manual logs |
| Processes | Separate encoding, follow-up, and checking |
| Files | Printed files, PDF folders, ledger sheets |
| Outputs | Manual reports, permits, delayed summaries |
| Main Risks | Duplication, delays, weak traceability, inconsistent backup |

The summary in Table 4.1 confirms that the core problem of the existing system is fragmentation. Inputs, processes, files, and outputs all exist, but they are not connected strongly enough to support fast and dependable administration. This diagnosis serves as the basis for the design choices presented in the proposed system.

## 4.2 Proposed System

### 4.2.1 System Overview

The proposed system is a web-based HOA operations dashboard that centralizes the major administrative functions of the association. It serves as a single interface for members, finance, RFID, documents, approvals, reports, and system settings. The application combines database-backed records with real generated outputs such as PDF forms, Excel reports, audit entries, and backup files.

By consolidating these functions, the system turns routine HOA operations into connected workflows rather than isolated tasks. A user can move from member records to payment history, from payment context to document processing, or from RFID-linked events to reporting within the same operational environment. This integration is a central improvement over the fragmented setup discussed earlier because it reduces the need to reconstruct a case from separate files.

### 4.2.2 System Objectives

The proposed system was designed to reduce fragmented data management in HOA operations, improve security traceability through RFID-assisted workflows, digitize document and permit handling, strengthen accountability through logs, reports, and backups, and provide an extensible platform that can grow with HOA operational needs. These objectives were intentionally framed to address not only the storage of records but also the full operational movement of information across the association's administrative activities.

### 4.2.3 System Scope

Table 4.2 shows the core scope of the proposed system.

| Functional Area | Scope |
| --- | --- |
| Authentication | Login, refresh, logout, account roles, account status |
| Members | Add, edit, search, activate or deactivate members |
| Finance | Dues schedule, contributions, transactions, standing, payment plans |
| RFID/Security | Card assignment, access logs, reader status, attendance |
| Documents | Upload, categorize, generate forms, download files |
| Approvals | Pending queue, action history, remarks |
| Reports | Member, financial, security, audit outputs |
| Settings | HOA name, backup settings, notification settings, reader counts |

The scope in Table 4.2 indicates that the project was designed as a complete administrative platform rather than a limited proof of concept. Each functional area contributes to the overall purpose of the system, and together they represent the minimum set of modules needed to support daily HOA office activity in a more organized and traceable manner.

### 4.2.4 System Justification

The system is justified by the operational need to combine administrative, financial, and security records in one environment. Instead of handling documents, payments, and RFID scans through unrelated tools, the proposed system ties them to a common member and administrator model. This makes the resulting records more searchable, easier to verify, and more useful for operational decisions.

The inclusion of document rules and shared permit package references is also important because HOA permits are not isolated files. A work permit may depend on other associated documents and related fee records. The proposed system directly addresses that requirement.

### 4.2.5 Data Flow Diagram

Figure 4.2. Proposed System Data Flow

```text
Superadmin / Staff / Approver          RFID Reader
            |                               |
            v                               v
                  Browser Dashboard
                         |
                         v
                Flask Application Layer
  ---------------------------------------------------------
  | Auth | Members | Finance | RFID | Documents | Reports |
  ---------------------------------------------------------
                         |
                         v
                SQLite / MySQL Database
                         |
        -----------------------------------------
        |                |            |          |
        v                v            v          v
     Uploaded Files   PDF Forms   Excel Export  Backups
```

The proposed data flow shows a more direct and controlled path from input to output. User actions and RFID events enter the same application layer, are validated under the same business rules, and are stored in the same database context before outputs are generated. This tighter flow is what allows the system to improve retrieval speed, workflow coordination, and auditability.

Figure 4.2 represents the redesigned data flow management of the proposed system. Unlike the previous setup, the figure shows that both human-generated transactions and RFID-generated events enter one operational environment through the browser dashboard and the Flask application layer. This means that whether the source is a login attempt, a member update, a payment posting, a document action, or a card scan, the information is evaluated by the same centralized software rules before it is stored.

The application layer in the figure also functions as the coordinating point of the entire system. It routes data into authentication, member management, finance, RFID, document, approval, and reporting functions while maintaining one shared database context. Once records are saved, the same stored data can support several outputs such as uploaded file references, generated PDF forms, spreadsheet exports, and backups. This is the key advantage illustrated by Figure 4.2: data is captured once, validated once, stored centrally, and then reused across several operational outputs. In defense terms, the figure proves that the proposed system improves data flow management by replacing scattered storage and repeated encoding with an integrated, rule-driven, and traceable information path.

## 4.3 Design

### 4.3.1 Standard and Conventions

The system follows several standards and conventions intended to improve consistency and maintainability. It uses route-based module organization for application services, consistent role names such as `superadmin`, `staff`, and `approver`, and status-driven records that rely on controlled values such as `pending`, `approved`, `rejected`, `active`, and `inactive`. The application also uses time-stamped records for auditability and operational history, normalized database tables with foreign-key relationships, file storage separated by purpose using `uploads/`, `exports/`, `backups/`, and `docs/`, and security controls based on password hashing, token validation, and audit logging.

These conventions are important because they help the project remain understandable as it grows. When routes, roles, statuses, and folders follow predictable patterns, maintenance becomes easier and operational errors become less likely. In a thesis context, this also shows that the system was developed with software quality considerations in mind, not only feature completion.

### 4.3.2 Data Specifications

#### 4.3.2.1 Unified Modeling Language (UML)

The application's actor-use case relationship is summarized in Figure 4.3.

Figure 4.3. Actor and Use Case Summary

| Actor | Major Use Cases |
| --- | --- |
| Superadmin | Manage admins, settings, backups, audit logs, members, finance, RFID, documents, reports |
| Staff | Manage members, record payments, process documents, assign RFID cards, view reports |
| Approver | Review pending documents, approve or reject records, review related details |
| Member record entity | Receives updates from finance, documents, RFID, and reporting modules |

The system behavior can also be described through several primary use cases. These include administrator authentication, member record management, contribution and transaction recording, RFID card assignment, access and attendance logging, document upload or generation, approval or rejection of records, and the generation of reports and backups. Taken together, these use cases show that the application is designed as a complete operations platform rather than a single-purpose administrative tool.

#### 4.3.2.2 Normalization

The database design follows standard relational normalization principles up to Third Normal Form (3NF):

In First Normal Form (1NF), fields contain atomic values and repeating groups are separated into dedicated tables. In Second Normal Form (2NF), data dependent on whole keys is placed in distinct tables such as `approvals`, `rfid_cards`, `meeting_attendance`, and `rental_payments`. In Third Normal Form (3NF), non-key attributes are separated from unrelated dependencies so that records such as members, admins, contributions, documents, and settings remain logically independent while still connected through keys.

This structure helps reduce redundancy and supports cleaner queries, reporting, and update operations.

#### 4.3.2.3 Table/File Layout

The implemented SQLite schema currently contains **28 application tables** in the active project database. Table 4.3 lists the major ones.

Table 4.3. Major Database Tables and Purpose

| Table | Purpose |
| --- | --- |
| `admins` | Administrator accounts and roles |
| `members` | Homeowner records |
| `rfid_cards` | Member RFID assignments |
| `admin_rfid_cards` | Admin RFID assignments |
| `access_logs` | Entry and exit records |
| `meeting_sessions` | Meeting metadata |
| `meeting_attendance` | Attendance scan results |
| `contributions` | Payment records |
| `transactions` | Income and expense entries |
| `documents` | Uploaded or generated documents |
| `document_form_data` | Stored HOA form builder values |
| `approvals` | Approval decisions |
| `work_permit_processing` | Permit processing checks and fees |
| `audit_trail` | Record-level audit history |
| `payment_plans` | Installment arrangements |
| `rentable_items` | Configured rental items |
| `rental_orders` | Rental transaction records |
| `permit_deliveries` | Sent permit history |
| `app_settings` | System configuration values |
| `revoked_tokens` | Session revocation control |

The database layout demonstrates that the system separates concerns into dedicated relational structures instead of storing everything in broad, ambiguous tables. This design supports maintainability, clearer reporting logic, and stronger control over how records relate to one another across members, finance, documents, approvals, and RFID events.

Table 4.4. Major File and Folder Layout

| Path | Purpose |
| --- | --- |
| `app.py` | Main Flask application and route handlers |
| `db.py` | Database engine abstraction and schema initialization |
| `hoa_form_config.py` | HOA document templates, rates, and form rules |
| `rfid_reader.py` | Windows-based RFID reader integration |
| `templates/` | Browser interface templates |
| `db/` | SQL schema and active SQLite database |
| `uploads/documents/` | Uploaded and generated files |
| `exports/` | Spreadsheet outputs |
| `backups/` | Database backups |
| `docs/` | Manuals, screenshots, and thesis support files |

The file and folder layout complements the database design by organizing generated outputs and support materials according to purpose. This separation is useful both operationally and academically because it shows how the project manages live records, generated artifacts, backups, and documentation in a structured way.

### 4.3.3 Screen Specifications

The system uses a dashboard-style interface. Table 4.5 summarizes the main screens.

Table 4.5. Screen Specifications

| Screen | Main Purpose | Key Actions |
| --- | --- | --- |
| Auth Portal | Administrator sign-in | Login, refresh session |
| Dashboard | Overall summary view | Review cards, charts, notifications, search |
| Members | Manage homeowner records | Add, edit, search, export |
| Financial | Record money-related operations | Post payments, record transactions, manage dues and plans |
| Security | RFID and access operations | Enroll cards, scan access, run attendance |
| Documents | File and form management | Upload, generate, download, process permits |
| Approvals | Review pending records | Approve, reject, add remarks |
| Reports | Generate reports and exports | Member, financial, security, audit, export outputs |
| Admin Center | Higher-level account control | Manage admin roles and admin RFID cards |
| Settings | Preferences and backups | Update settings, create or restore backups |

The screen organization reflects a workflow-centered design approach. Instead of presenting users with generic menus, the dashboard groups tasks according to real administrative responsibilities such as member management, finance processing, security monitoring, approval review, and reporting. This makes the interface easier to understand for office users who are more familiar with operational tasks than with technical system structure.

### 4.3.4 Report/Form Specifications

The system supports both analytical and operational outputs.

Table 4.6. Report and Form Specifications

| Output | Format | Description |
| --- | --- | --- |
| Member report | CSV/JSON/API response | Member listing and status data |
| Financial report | CSV/Excel/API response | Contributions, transactions, standing support |
| Security report | CSV/API response | Attendance and access-related events |
| Audit export | CSV | Action history by administrator |
| HOA payment export | Excel | Spreadsheet-style payment output |
| Work permit | PDF | HOA-generated permit form |
| Construction bond form | PDF | HOA-generated bond application form |
| Gate pass | PDF | Permit package movement form |
| Construction bond release | PDF | Release follow-up form |
| Rental forms | PDF | Parking, clubhouse, basketball rental outputs |

These outputs are significant because they show that the system does not end with data entry and storage. It also transforms stored records into practical documents and reports that can be used directly by the association. This strengthens the claim that the project is ready for operational demonstration because the outputs correspond to actual administrative deliverables rather than theoretical records alone.

### 4.3.5 Visual Table of Contents

The system is best understood not only through tables and descriptions but also through the operational interfaces that were implemented in the project. The following figures present the actual dashboard screens used in the current build of the application. These visuals support the design discussion by showing that the project already contains working interfaces for member administration, finance operations, RFID-based security handling, document processing, approvals, reports, administrative control, and settings management.

Figure 4.4. Members Directory Screen

The members directory is the center of the operational data model because finance, documents, RFID assignments, and reporting activities are all linked to member records.

Figure 4.5. Financial Operations Screen

The financial screen demonstrates how the application handles shared dues schedules, contribution posting, transaction logging, member standing, and related payment workflows.

Figure 4.6. Security and RFID Screen

The security screen shows the integration of card enrollment, live scan capture, access logging, and meeting attendance under one administrative interface.

Figure 4.7. Documents and Permit Processing Screen

The documents screen demonstrates that uploaded records, form exports, permit package references, and processing checks are all handled within the same workflow environment.

Figure 4.8. HOA Form Builder Screen

The form builder confirms that the project is capable of producing HOA-specific document outputs based on existing association forms rather than generic layouts.

Figure 4.9. Approvals Queue Screen

The approvals interface provides the working basis for pending review, action history, and decision traceability for documents that require formal approval.

Figure 4.10. Reports Center Screen

The reports center shows the system's support for operational summaries and export-oriented outputs that assist accountability and monitoring.

Figure 4.11. Admin Center Screen

The admin center provides centralized controls for administrator accounts, roles, and RFID-enabled admin credentials.

Figure 4.12. Settings and Backups Screen

The settings and backups screen demonstrates that the system also supports operational configuration and database protection functions beyond day-to-day transactional tasks.

### 4.3.6 Program Specifications

The implementation is composed of a small number of high-responsibility modules. Table 4.7 summarizes them.

Table 4.7. Program Modules and Responsibilities

| Module | Responsibility |
| --- | --- |
| `app.py` | Main application routes, business logic, reporting, output generation |
| `db.py` | Database connection handling for SQLite and MySQL |
| `hoa_form_config.py` | Form definitions, rates, labels, document rules, work scopes |
| `rfid_reader.py` | Reader detection and UID capture from a compatible HID device |
| `templates/hoa-dashboard.html` | Main dashboard user interface |
| `scripts/generate_manual_pdf.py` | Documentation generation support |
| `scripts/capture_manual_screenshots.py` | Visual manual capture support |

The application currently exposes **103 Flask routes**, indicating that the system is implemented as a multi-module operational platform rather than a static prototype.

The modular distribution of responsibilities also makes the codebase easier to explain and defend. Core application behavior, database setup, HOA-specific business rules, RFID handling, and interface presentation are separated into recognizable components. This does not remove interdependence between modules, but it improves readability and supports future enhancement or maintenance.

## 4.4 Implementation

### 4.4.1 System Coding

#### 4.4.1.1 Programming Language

The primary implementation language of the system is **Python**, which is used for backend services, business rules, security checks, report generation, and RFID handling. Supporting languages include SQL for schema definition and queries, HTML for page structure, CSS for layout and styling, and JavaScript for browser interactions and dashboard behavior. The use of these technologies reflects the need to combine server-side logic, persistent storage, and interactive browser-based operation within one practical platform.

#### 4.4.1.2 Special Purpose Language Tools

The system uses several major frameworks and libraries that support different aspects of the application. Flask serves as the main web framework, while Flask-CORS supports cross-origin configuration and Flask-JWT-Extended handles access and refresh token processing. Password security is supported through bcrypt. SQLite acts as the default embedded database, while MySQL Connector enables optional server-backed connectivity. OpenPyXL is used for spreadsheet export generation, PyMuPDF and ReportLab are used for PDF manipulation and generation, and Pillow supports image handling in form output. On the interface side, Tailwind CSS and Chart.js support dashboard styling and visualization. Together, these tools provide the technical foundation needed for a full operational information system rather than a static demonstrator.

### 4.4.2 System Testing

#### 4.4.2.1 Testing Objectives

The testing process aimed to verify that core routes accept valid inputs and reject invalid data, that member, finance, RFID, and document records are stored correctly, that approval and permit workflows enforce required conditions, that reports, generated forms, and backup outputs are produced successfully, and that security-related behaviors such as authentication, audit logging, and account restrictions function as intended. These objectives were selected because they reflect the most important operational risks in an HOA administration environment.

#### 4.4.2.2 Test Case Design

Representative test cases are shown in Table 4.8.

Table 4.8. Representative Test Cases

| Test ID | Module | Input/Action | Expected Result |
| --- | --- | --- | --- |
| TC-01 | Authentication | Valid username and password | Dashboard session is created |
| TC-02 | Authentication | Invalid password | Login is rejected |
| TC-03 | Members | Add member with required fields | New member appears in directory |
| TC-04 | Finance | Post valid contribution | Contribution is saved and reflected in member profile |
| TC-05 | RFID | Capture and assign card to member | RFID UID is stored in `rfid_cards` |
| TC-06 | Attendance | Start session and scan valid card | Attendance record is stored |
| TC-07 | Documents | Upload valid document | Document appears in library |
| TC-08 | Form Builder | Export work permit with complete values | PDF file is generated in uploads |
| TC-09 | Approvals | Approve pending document as authorized user | Approval history is recorded |
| TC-10 | Backups | Create manual backup | Backup file is generated and listed |

The representative cases were selected to cover both common and high-risk workflows. Authentication, member updates, payment posting, RFID activity, document generation, approvals, and backup creation represent the areas where failure would have the greatest effect on normal HOA operations. By verifying these functions, the testing discussion addresses the most important operational requirements of the project.

#### 4.4.2.2.1 White Box and Black Box Testing

**White Box Testing**

White box testing focused on the internal behavior of the implemented modules, especially helper functions, route conditions, state changes, and rule validation. Particular attention was given to authentication flow, RFID capture logic, approval handling, payment validation, and document requirement checks.

This form of testing was important because many of the system's most critical behaviors depend on conditional logic rather than on visible interface output alone. A route may appear to work on the surface while still failing to enforce role restrictions, duplicate checks, or dependent workflow rules. White box testing therefore helped verify that internal control logic behaved as intended.

**Black Box Testing**

Black box testing focused on user-facing behavior. Inputs were supplied through the dashboard or route interfaces, and outputs were observed through returned messages, stored records, generated files, and visible module updates.

This complementary perspective was necessary because the end users of the system interact primarily with the application as a service rather than as source code. From a user standpoint, the most important question is whether the right result appears after a valid action and whether invalid actions are rejected clearly and consistently. Black box testing helped confirm that the implemented workflows were understandable and operational from that external viewpoint.

#### 4.4.2.2.2 Testing Requirements

The test environment requires a Windows machine for local RFID reader validation, a Python runtime with the required packages installed, browser access to the Flask dashboard, database initialization through the provided schema, and the HOA template files used for document export testing. These requirements ensure that both the application logic and the hardware-dependent RFID workflow can be evaluated under realistic operating conditions.

#### 4.4.2.3 Test Plan

##### 4.4.2.3.1 Testing Stages

The test plan was organized into several stages. It began with unit checking of helper logic and validations, followed by integration testing across related modules such as members with RFID, finance with reports, and documents with approvals. After integration behavior was checked, user interface workflow testing was performed through the dashboard. Output testing then focused on forms, exports, and backups. The last stage involved a regression-oriented review after fixes and workflow alignment to ensure that later revisions did not introduce new inconsistencies into previously working modules.

##### 4.4.2.3.2 Testing Schedules

Table below may be updated with the actual thesis schedule.

| Stage | Suggested Schedule |
| --- | --- |
| Requirements review | `[[Insert date range]]` |
| Module development | `[[Insert date range]]` |
| Internal testing | `[[Insert date range]]` |
| Revisions and refinements | `[[Insert date range]]` |
| Final thesis documentation | `[[Insert date range]]` |

Although the exact dates remain to be finalized, the schedule is arranged to reflect the logical progression of a software-development study. Each stage depends on the completion and review of the previous one, ensuring that implementation and documentation remain grounded in verified outputs rather than in assumptions alone.

#### 4.4.2.4 System Implementation

The present project workspace demonstrates that the system has moved beyond proposal stage and into working implementation. The active SQLite database and generated files provide direct evidence of operational use and module integration. The counts shown below reflect the current workspace snapshot of the project database and application routes at the time of manuscript updating.

Table 4.9. Demo Implementation Summary

| Implemented Artifact | Observed Count in Current Workspace |
| --- | --- |
| Database tables | 28 |
| Flask routes | 103 |
| Admin accounts | 2 |
| Member records | 12 |
| Member RFID cards | 12 |
| Access log records | 20 |
| Contributions | 20 |
| Documents | 20 |
| Approvals | 8 |
| Meeting sessions | 4 |
| Transactions | 9 |
| Audit trail entries | 43 |
| Permit deliveries | 1 |

The current implementation also includes eight HOA document templates defined in the form configuration, eight form-builder templates for HOA document generation, five default rentable items, working dashboard manuals and screenshot-based visual documentation, generated sample outputs in `uploads/documents/`, spreadsheet export output in `exports/HOA_Report_Output.xlsx`, and backup files in `backups/`. These implementation details further indicate that the project includes both software logic and supporting operational artifacts needed for actual usage and demonstration.

These outputs support the claim that the system already performs real data handling, form generation, export, and logging tasks rather than serving as a wireframe-only prototype.

The values in Table 4.9 are especially useful because they show implementation breadth across several modules at the same time. The presence of member records, RFID assignments, access logs, financial records, documents, approvals, and audit entries indicates that the database is not populated in only one area. Instead, the current build reflects a system whose interconnected modules have already been exercised in a meaningful way.

The current implementation can also be discussed using the available operational counts stored in the active demonstration database. These charts do not replace formal user evaluation, but they help show the present state of implemented records and workflows in the running system. The resulting visual summaries make the discussion clearer than text-only enumeration because they show how the current dataset is distributed across document review, access monitoring, and general implementation coverage.

Figure 4.13. Document Status Distribution

The document status chart shows that the system is already handling pending, approved, and rejected document states, indicating that the approval module is not merely planned but already active within the project dataset.

Figure 4.13 is important to data flow management because it visualizes the movement of documents across processing states. A pending status represents records that have already entered the system but are still waiting for review, while approved and rejected statuses represent documents that have already passed through a decision point. This means the graph does not merely count files; it shows how document data progresses through the workflow from submission to resolution.

From a management standpoint, the graph can also be used to interpret workflow health. A high concentration of pending records may indicate review bottlenecks, while the presence of approved and rejected records confirms that the system is successfully moving documents through evaluation and outcome recording. For the thesis, this figure supports the claim that document information is actively routed, classified, and finalized within the platform rather than stored as inactive files.

Figure 4.14. Access Log Distribution

The access log chart shows that the RFID and security components are already producing both entry and exit records, supporting the claim that the system's access-monitoring workflow is operational.

Figure 4.14 explains how RFID-generated data is managed after scanning. Each card event is not simply captured as a raw scan but is classified into a specific log type such as entry or exit, stored in the database, and made available for later monitoring and verification. This distinction is important because security-related data flow requires more than proof of activity; it must also indicate what kind of activity occurred and when it occurred.

In operational terms, the graph shows that the system is capable of handling two-way access events rather than one-directional logging only. This supports stronger traceability because administrators can review movement patterns, verify presence records, and identify whether access events were captured properly. The figure therefore demonstrates that RFID data is flowing correctly from the reader to the application, into the database, and finally into a monitoring-oriented reporting view.

Figure 4.15. Implementation Record Snapshot

The implementation snapshot chart summarizes selected record groups in the current database and shows that multiple modules are already populated with live or demonstration data rather than empty structures.

Figure 4.15 provides a broader explanation of data flow management by showing that several major modules of the system are populated at the same time. The presence of records across members, RFID cards, documents, contributions, transactions, approvals, attendance, and audit logs indicates that data is not being captured in only one isolated section of the application. Instead, it is moving across the different operational areas that the system was designed to connect.

This figure is especially useful in a final defense because it shows evidence of cross-module activity. If only one category contained records, the system could still be interpreted as incomplete or narrowly tested. However, because several categories already contain data, the chart supports the argument that the platform's workflows are interacting meaningfully. In other words, Figure 4.15 demonstrates that the system's data flow is not theoretical; it is already active across multiple modules and outputs in the current implementation.

Taken together, the implementation counts, generated outputs, interface screens, and operational charts provide a coherent body of evidence that the developed system has moved beyond conceptual design. The findings presented in this chapter support the argument that the application already performs the essential functions claimed in the study and that it is suitable for academic defense as a working software-development project.

##### 4.4.2.4.1 Resource Requirements

###### 4.4.2.4.1.1 Hardware Requirements

Table 4.10. Hardware Requirements

| Resource | Minimum Requirement | Recommended Requirement |
| --- | --- | --- |
| Computer | Dual-core desktop or laptop | Modern desktop or laptop |
| Memory | 4 GB RAM | 8 GB RAM or higher |
| Storage | 5 GB free space | 20 GB free space or higher |
| Display | Standard monitor | 1080p display |
| RFID hardware | Compatible USB HID RFID reader | Compatible reader with dedicated workstation |
| Connectivity | Local network optional | Stable LAN or secured local deployment |
| Ports | 1 available USB port | Multiple USB ports for peripherals |

The hardware requirements suggest that the project can be adopted without unusually expensive equipment. A standard office computer, sufficient memory, basic storage, and a compatible RFID reader are enough to support the current implementation. This matters because a technically sound system is more practical when its infrastructure demands are realistic for the organization that may use it.

###### 4.4.2.4.1.2 Software Requirements

Table 4.11. Software Requirements

| Resource | Requirement |
| --- | --- |
| Operating system | Windows for local RFID operation |
| Python runtime | Python 3.x |
| Web framework | Flask |
| Browser | Modern Chromium-based browser or equivalent |
| Database | SQLite by default or MySQL for server-backed deployment |
| Libraries | Flask-JWT-Extended, bcrypt, OpenPyXL, ReportLab, PyMuPDF, Pillow |
| Optional services | SMTP server for email delivery, MySQL server for alternate DB engine |

The software stack is likewise consistent with the needs of a maintainable web application. It combines widely used development tools with libraries that directly support the project's operational requirements, such as authentication, document generation, exports, and imaging. This reinforces the view that the system was assembled as a practical working platform rather than as a purely academic simulation.

---

# CHAPTER V
# CONCLUSION AND RECOMMENDATION

This chapter presents the conclusions drawn from the study and the recommendations offered for future enhancement, wider deployment, and further evaluation of the developed system.

## 5.1 Conclusion

This study successfully transformed the earlier proposal into a working software-development project and a defense-ready manuscript aligned to the SEA format for software systems. The general objective of the study was achieved through the development of a web-based database management system with RFID integration capable of centralizing the major operational needs of an HOA, including member management, financial tracking, document handling, permit workflows, approval routing, reporting, audit logging, and backup support.

The specific objectives of the study were likewise addressed. The developed application centralizes homeowner, administrator, finance, document, approval, and security records into one database-backed environment; it enforces role-based access for superadmin, staff, and approver accounts; it integrates RFID-supported workflows for enrollment, access logging, and meeting attendance; and it supports operational HOA processes such as dues management, transactions, document generation, permit tracking, reports, and backups. The implemented project differs from the earlier proposal assumptions by reflecting the actual deployed architecture: a Flask-based browser dashboard with SQLite or MySQL support and a Windows-connected local USB RFID reader. This correction is important because it grounds the thesis in the real system that was built.

Evidence from the active database, generated forms, exports, backup files, dashboard interfaces, and implementation charts shows that the system is already capable of supporting realistic HOA office workflows. Overall, the study concludes that the proposed system is a feasible, practical, and defensible digital solution for improving data organization, operational accountability, and access-related traceability in HOA administration.

More broadly, the study shows that HOA operational problems are best addressed through integration rather than through isolated digital tools. When member data, finance activity, RFID events, document workflows, and administrative reporting are brought into one system, the association gains a clearer and more dependable operational picture. This integrated approach is the main contribution of the project and the main reason the developed system is suitable for final defense presentation as a software-development output.

## 5.2 Recommendations

In view of the findings of the study, the system may be extended through the addition of a resident-facing portal for viewing dues, permit status, and downloadable forms. Such an extension would allow the platform to support not only office operations but also direct service access for homeowners and related stakeholders. If implemented carefully, this would further reduce manual inquiries and strengthen the responsiveness of the association.

RFID support may also be expanded to multiple readers and distributed entry points if the HOA requires broader physical deployment. In the same way, the system would benefit from stronger analytics for finance trends, compliance summaries, and security patterns, especially if the association intends to use the platform not only for record keeping but also for planning and performance monitoring. These enhancements would deepen the system's value as a decision-support tool.

Formal user acceptance testing with HOA officers and staff should also be conducted and inserted into the final manuscript if such evaluation data become available. This would provide stronger evidence of usability, satisfaction, and fitness for actual office deployment. If the HOA eventually needs multi-terminal access beyond a single local workstation, cloud or server deployment may also be considered to support broader availability, centralized maintenance, and more consistent operational access.

Finally, stronger notification workflows such as SMS, email reminders, and scheduled alerts may further improve responsiveness in approvals, dues monitoring, and compliance-related tasks. Future work may also strengthen data privacy controls, deployment hardening, and recovery planning so that the project can mature from a strong working implementation into a more fully institutionalized HOA information system.

---

## BIBLIOGRAPHY

[1] Y. Sun, J. Zhang, Y. Xiong, and G. Zhu, "Data security and privacy in cloud computing," *International Journal of Distributed Sensor Networks*, vol. 10, no. 7, Jul. 2014.

[2] W. Clarke and M. Freedman, "The rise and effects of homeowners associations," *Journal of Urban Economics*, vol. 112, pp. 1-15, 2019.

[3] H. D. Salih, A. Al-Sadawi, and H. Alsharqi, "Attendance and Information System using RFID and Web-Based Application for Academic Sector," *International Journal of Advanced Computer Science and Applications*, vol. 9, no. 1, 2018.

[4] A. M. Costin, J. Teizer, and B. Schoner, "RFID and BIM-enabled worker location tracking to support real-time building protocol and data visualization," 2015.

[5] Department of Human Settlements and Urban Development, "List of Homeowners Association," DHSUD, Philippines.

[6] M. Ma, "Design and Realization of Residential Property Management Information System Based on Browser/Server Mode," 2021.

[7] J. M. Alinea, C. C. Escolano, and R. A. O. Magallon, "Mobile-Based Household Profiling System for a Barangay in Quezon, Philippines," *Asia Pacific Journal of Human Development and Family Studies*, vol. 1, no. 1, pp. 81-86, 2022.

[8] S. Hameed, S. M. T. Saquib, M. ul Hassan, and F. Junejo, "RFID-Based Attendance and Assessment System with Wireless Database Records," *Procedia - Social and Behavioral Sciences*, vol. 195, pp. 2889-2895, 2015.

[9] M. Szczepanska, "Social Aspects of Managing Homeowner Associations," *Real Estate Management and Valuation*, vol. 23, no. 1, pp. 55-62, 2015.

[10] F. Wang, "Determinants of the Effectiveness of Chinese Homeowner Associations in Solving Neighborhood Issues," *Urban Affairs Review*, vol. 50, no. 3, pp. 311-339, 2014.

[11] K. Anandaraj and S. Sree, "Data Privacy and Security in Cloud Computing: A Comprehensive Review of Existing Approaches, Challenges, and Future Directions," *SN Computer Science*, vol. 3, no. 3, 2022.

[12] J. L. Bayobo, R. N. Monreal, M. Sultana, and J. L. Abamo, "Beyond Power Outages: The Cybersecurity Threat to the Electric Cooperatives in the Philippines and the Need for Data Privacy Awareness," *International Journal of Computing Sciences Research*, vol. 1, no. 1, pp. 1-7, 2017.

[13] T. Karygiannis, B. Eydt, G. Barber, L. Bunn, and T. Phillips, "Guidelines for Securing Radio Frequency Identification (RFID) Systems," NIST Special Publication 800-98, 2007.

[14] M. R. Rieback, B. Crispo, and A. S. Tanenbaum, "The Evolution of RFID Security," *IEEE Pervasive Computing*, vol. 5, no. 1, pp. 62-69, 2006.

[15] C. Munoz-Ausecha, J. Ruiz-Rosero, and G. Ramirez-Gonzalez, "RFID Applications and Security Review," *Computation*, vol. 9, no. 6, 2021.

[16] S. L. De Groote and J. L. Dorsch, "Measuring use patterns of online journals and databases," *Journal of the Medical Library Association*, vol. 91, no. 2, pp. 231-240, 2003.

---

## APPENDICES

### Appendix A. Suggested Figures to Insert

Use the screenshot assets under `docs/manual_assets/screenshots/` as figure insertions for the final formatted manuscript.

### Appendix B. Sample System Outputs

The workspace already contains sample outputs that may be cited or inserted into the final thesis. These include the spreadsheet export file stored at `exports/HOA_Report_Output.xlsx`, the generated permit and form PDFs stored under `uploads/documents/`, and the backup files stored in `backups/`.

### Appendix C. Source Code Components

The principal source code components of the project include `app.py`, `db.py`, `hoa_form_config.py`, `rfid_reader.py`, and `templates/hoa-dashboard.html`. These files contain the major implementation logic, data configuration, RFID integration, and browser interface of the developed system.

### Appendix D. User Manual

The application manual already exists in the project and may be attached as a supporting appendix. The available versions are `docs/APPLICATION_MANUAL.md` and `docs/APPLICATION_MANUAL.pdf`.

### Appendix E. Thesis Completion Notes

Refer to `docs/BARRIOS_FINAL_DEFENSE_OPEN_ITEMS.md` for remaining items that should be updated with your actual details.

---

## CURRICULUM VITAE

**Name:** Olann S. Barrios  
**Address:** `[[Insert Current Address]]`  
**Email:** `[[Insert Email]]`  
**Contact Number:** `[[Insert Contact Number]]`

**Educational Background**

College: `[[Insert College Information]]`  
Secondary Education: `[[Insert Secondary Education Information]]`  
Primary Education: `[[Insert Primary Education Information]]`

**Research Interests**

The researcher's areas of interest include web applications, database systems, RFID-enabled systems, and community information systems.

**Projects and Technical Skills**

The researcher's project and technical background includes Python and Flask development, SQL database design, RFID-assisted system workflows, PDF and report generation, and frontend dashboard implementation.
