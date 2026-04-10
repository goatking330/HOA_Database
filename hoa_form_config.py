from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_HOA_FILES_DIR = BASE_DIR / "HOAFiles"

COMPLAINT_FORM_RULE_NOTE = (
    "Use this to document a homeowner complaint with details and signature."
)
WORK_PERMIT_RULE_NOTE = (
    "Approve once the permit package is on file and the work-permit requirements in the form, such as layout/design, contractor details, and workers' IDs, have been checked."
)
CONSBOND_FORM_RULE_NOTE = (
    "Approve once the required construction bond and admin fee are recorded. The construction bond is held during the work and later returned through the release form."
)
GATE_PASS_RULE_NOTE = (
    "Use with the permit package for contractor delivery entry and material/item manifest tracking. Approve after the related work permit and construction bond are approved."
)
CONSTRUCTION_BOND_RELEASE_RULE_NOTE = (
    "File after construction is completed and inspected, including any violations, deductions, remarks, and release total."
)
PARKING_RENTAL_RULE_NOTE = (
    "Homeowners-only parking form. Use daily or monthly terms at Php 200/day or Php 3,500/month on the registered slot."
)
CLUBHOUSE_RENTAL_RULE_NOTE = (
    "Event-only form. File at least 1 day before use, stay within 50 guests and 20 non-residents, and end by 10:00 PM."
)
BASKETBALL_RENTAL_RULE_NOTE = (
    "Event-only form. File at least 1 day before use, stay within 6:00 AM-8:00 PM, and use a guest list for non-residents."
)
ANNEX_A_GUEST_LIST_RULE_NOTE = (
    "Use this app form when Annex A or another guest list is required for non-resident guests."
)
TABLES_CHAIRS_RENTAL_RULE_NOTE = (
    "Use this app form for tables and chairs requests so the rental can be monitored even without an original HOA PDF."
)

DOCUMENT_TEMPLATE_LIBRARY = (
    {
        "key": "complaint_form",
        "file_name": "ComplaintForm.png",
        "label": "Complaint Form",
        "document_type": "complaint_form",
        "group": "general",
        "rule_note": COMPLAINT_FORM_RULE_NOTE,
    },
    {
        "key": "work_permit",
        "file_name": "NDHOAI - WORK PERMIT.pdf",
        "label": "Work Permit",
        "document_type": "work_permit",
        "group": "permit",
        "rule_note": WORK_PERMIT_RULE_NOTE,
    },
    {
        "key": "consbond_form",
        "file_name": "NDHOAI - CONSBOND APPFORM.pdf",
        "label": "ConsBond Form",
        "document_type": "consbond_form",
        "group": "permit",
        "rule_note": CONSBOND_FORM_RULE_NOTE,
    },
    {
        "key": "gate_pass",
        "file_name": "NDHOAI - GATE PASS.pdf",
        "label": "Gate Pass",
        "document_type": "gate_pass",
        "group": "permit",
        "rule_note": GATE_PASS_RULE_NOTE,
    },
    {
        "key": "construction_bond_release",
        "file_name": "NDHOAI - Construction Bond Release.pdf",
        "label": "Construction Bond Release",
        "document_type": "construction_bond_release",
        "group": "compliance",
        "rule_note": CONSTRUCTION_BOND_RELEASE_RULE_NOTE,
    },
    {
        "key": "parking_rental",
        "file_name": "NDHOAI - PAY PARKING RENTAL.pdf",
        "label": "Parking Rental Form",
        "document_type": "parking_rental",
        "group": "rental",
        "rule_note": PARKING_RENTAL_RULE_NOTE,
    },
    {
        "key": "clubhouse_rental",
        "file_name": "NDHOAI - CLUBHOUSE RENTAL.pdf",
        "label": "Clubhouse Rental Form",
        "document_type": "clubhouse_rental",
        "group": "rental",
        "rule_note": CLUBHOUSE_RENTAL_RULE_NOTE,
    },
    {
        "key": "basketball_court_rental",
        "file_name": "NDHOAI - BASKETBALL COURT RENTAL.pdf",
        "label": "Basketball Court Rental Form",
        "document_type": "basketball_court_rental",
        "group": "rental",
        "rule_note": BASKETBALL_RENTAL_RULE_NOTE,
    },
)

FIXED_RENTAL_ITEM_RATES = {
    "tables": 100.0,
    "chairs": 10.0,
}

PARKING_RENTAL_RATES = {
    "daily": 200.0,
    "monthly": 3500.0,
}

CLUBHOUSE_BASE_RATE = 1500.0
CLUBHOUSE_ADDITIONAL_HOURLY_RATE = 150.0
CLUBHOUSE_CASH_BOND = 500.0
BASKETBALL_BASE_RATE = 1500.0

TRANSACTION_GROUP_LABELS = {
    "general": "General Entry",
    "construction_bond_held": "Construction Bond",
    "construction_admin_fee": "Admin Fee",
    "construction_bond_release": "Construction Bond Return",
    "rental_payment": "Rental Income",
    "parking_fee": "Parking Fee",
    "fine_income": "Fine / Penalty",
    "contribution": "Contribution",
    "membership_fee": "Membership Fee",
}

RENTAL_TERM_LABELS = {
    "per_unit": "Per Unit",
    "daily": "Daily",
    "monthly": "Monthly",
    "event": "One-Time Event",
}

RENTAL_RULE_GUIDANCE = {
    "parking_rental": {
        "rate_note": "Php 200/day or Php 3,500/month.",
        "usage_note": " Homeowners only, on the registered pay parking slot.",
    },
    "clubhouse_rental": {
        "rate_note": "Php 1,500 for the first 5 hours, then Php 150/hour, plus Php 500 refundable cash bond.",
        "usage_note": " Event-only use; max 50 guests, max 20 non-residents, and all activities must end by 10:00 PM.",
    },
    "basketball_court_rental": {
        "rate_note": "Php 1,500 for 3 hours, or 5 hours if association dues are updated.",
        "usage_note": " Event-only use from 6:00 AM to 8:00 PM, with a guest list for non-residents.",
    },
    "tables_chairs_rental": {
        "rate_note": "Tables are Php 100 each and chairs are Php 10 each.",
        "usage_note": " Use this app form so delivery, pickup, and quantity can be monitored.",
    },
}

DEFAULT_RENTAL_ITEMS = (
    {
        "item_name": "Parking Rental",
        "category": "parking",
        "unit_price": 200.0,
        "aliases": ("rent parking",),
    },
    {
        "item_name": "Clubhouse Rental",
        "category": "clubhouse",
        "unit_price": 1500.0,
        "aliases": (),
    },
    {
        "item_name": "Basketball Court Rental",
        "category": "basketball_court",
        "unit_price": 1500.0,
        "aliases": (),
    },
    {
        "item_name": "Tables",
        "category": "furniture",
        "unit_price": 100.0,
        "aliases": ("rent tables",),
    },
    {
        "item_name": "Chairs",
        "category": "furniture",
        "unit_price": 10.0,
        "aliases": ("rent chairs",),
    },
)

FORM_CONTROL_PREFIXES = {
    "complaint_form": "CMP",
    "work_permit": "WP",
    "consbond_form": "CB",
    "gate_pass": "GP",
    "construction_bond_release": "RCBR",
    "parking_rental": "PPR",
    "clubhouse_rental": "CHR",
    "basketball_court_rental": "BHR",
}

WORK_SCOPE_OPTIONS = (
    {
        "value": "window_type_acu_installation",
        "label": "Window-Type ACU Installation",
        "bond_amount": 0.0,
        "admin_fee": 0.0,
        "category": "ingress",
        "template_labels": {
            "work_permit": "Window-Type ACU Installation",
            "consbond_form": "Window-Type ACU Installation",
        },
    },
    {
        "value": "internet_cable_installation",
        "label": "Internet & CATV Installation",
        "bond_amount": 0.0,
        "admin_fee": 0.0,
        "category": "ingress",
        "template_labels": {
            "work_permit": "Internet & CATV Installation",
            "consbond_form": "Internet & CATV Installation",
        },
    },
    {
        "value": "bringing_in_appliances",
        "label": "Bringing in of Appliances",
        "bond_amount": 0.0,
        "admin_fee": 0.0,
        "category": "ingress",
        "template_labels": {
            "work_permit": "Bringing in of Appliances",
            "consbond_form": "Bringing in of Appliances",
        },
    },
    {
        "value": "other_ingress_egress",
        "label": "Other Ingress/Egress",
        "bond_amount": 0.0,
        "admin_fee": 0.0,
        "category": "ingress",
        "template_labels": {
            "work_permit": "Other Ingress/Egress",
            "consbond_form": "Other Ingress/Egress",
        },
    },
    {
        "value": "canopy",
        "label": "Canopy",
        "bond_amount": 2000.0,
        "admin_fee": 500.0,
        "category": "minor",
        "template_labels": {
            "work_permit": "Canopy",
            "consbond_form": "Canopy",
        },
    },
    {
        "value": "split_type_acu_installation",
        "label": "Split-type ACU Installation",
        "bond_amount": 2000.0,
        "admin_fee": 500.0,
        "category": "minor",
        "template_labels": {
            "work_permit": "Split-type ACU Installation",
            "consbond_form": "Split-type ACU Installation",
        },
    },
    {
        "value": "window_grills_installation",
        "label": "Window Grills Installation",
        "bond_amount": 2000.0,
        "admin_fee": 500.0,
        "category": "minor",
        "template_labels": {
            "work_permit": "Window Grills Installation",
            "consbond_form": "Window Grills Installation",
        },
    },
    {
        "value": "hanging_cabinet_installation",
        "label": "Hanging Cabinet Installation",
        "bond_amount": 2000.0,
        "admin_fee": 500.0,
        "category": "minor",
        "template_labels": {
            "work_permit": "Hanging Cabinet Installation",
            "consbond_form": "Hanging Cabinet Installation",
        },
    },
    {
        "value": "door_window_screen_installation",
        "label": "Door & Window Screen Installation",
        "bond_amount": 2000.0,
        "admin_fee": 500.0,
        "category": "minor",
        "template_labels": {
            "work_permit": "Door & Window Screen Installation",
            "consbond_form": "Door & Window Screen Installation",
        },
    },
    {
        "value": "minor_house_repair",
        "label": "Minor House Repair",
        "bond_amount": 2000.0,
        "admin_fee": 500.0,
        "category": "minor",
        "template_labels": {
            "work_permit": "Minor House Repair",
            "consbond_form": "Minor House Repair",
        },
    },
    {
        "value": "minor_package_bond",
        "label": "Package Bond (3 or more minor works)",
        "bond_amount": 5000.0,
        "admin_fee": 1000.0,
        "category": "minor",
        "template_labels": {
            "work_permit": "Package Bond (3 or more minor works)",
            "consbond_form": "Package Bond (3 or more minor works)",
        },
    },
    {
        "value": "ceiling_installation",
        "label": "Ceiling Installation",
        "bond_amount": 10000.0,
        "admin_fee": 2500.0,
        "category": "major",
        "template_labels": {
            "work_permit": "Ceiling Installation",
            "consbond_form": "Ceiling Installation",
        },
    },
    {
        "value": "wall_partitions",
        "label": "Wall Partitions",
        "bond_amount": 10000.0,
        "admin_fee": 2500.0,
        "category": "major",
        "template_labels": {
            "work_permit": "Wall Partitions",
            "consbond_form": "Wall Partitions",
        },
    },
    {
        "value": "general_painting_works",
        "label": "General Painting Works",
        "bond_amount": 10000.0,
        "admin_fee": 2500.0,
        "category": "major",
        "template_labels": {
            "work_permit": "General Painting Works",
            "consbond_form": "General Painting Works",
        },
    },
    {
        "value": "floor_tile_works",
        "label": "Floor Tile Works",
        "bond_amount": 10000.0,
        "admin_fee": 2500.0,
        "category": "major",
        "template_labels": {
            "work_permit": "Floor Tile Works",
            "consbond_form": "Floor Tile Works",
        },
    },
    {
        "value": "combined_unit_doors",
        "label": "Combined Unit Doors",
        "bond_amount": 10000.0,
        "admin_fee": 2500.0,
        "category": "major",
        "template_labels": {
            "work_permit": "Combined Unit Doors",
            "consbond_form": "Combined Unit Doors",
        },
    },
    {
        "value": "service_area_improvement",
        "label": "Service Area Improvement",
        "bond_amount": 10000.0,
        "admin_fee": 2500.0,
        "category": "major",
        "template_labels": {
            "work_permit": "Service Area Improvement",
            "consbond_form": "Service Area Improvement",
        },
    },
    {
        "value": "gate_fence",
        "label": "Gate/Fence",
        "bond_amount": 10000.0,
        "admin_fee": 2500.0,
        "category": "major",
        "template_labels": {
            "work_permit": "Gate/Fence",
            "consbond_form": "Gate/Fence",
        },
    },
    {
        "value": "major_package_bond",
        "label": "Package Bond (3 or more major works)",
        "bond_amount": 25000.0,
        "admin_fee": 2500.0,
        "category": "major",
        "template_labels": {
            "work_permit": "Package Bond (3 or more Works)",
            "consbond_form": "Package Bond (3 or more major works)",
        },
    },
)

WORK_PERMIT_REQUIREMENT_OPTIONS = (
    {"value": "construction_bond_receipt", "label": "Construction Bond Receipt"},
    {"value": "admin_fee_receipt", "label": "Admin Fee Receipt"},
    {"value": "drawing_layout", "label": "Drawing/Layout"},
    {"value": "contractor_id_copy", "label": "Contractor ID / Valid ID"},
    {"value": "workers_id_copy", "label": "Workers' IDs"},
)

CONSBOND_REQUIREMENT_OPTIONS = (
    {"value": "permit_to_occupy", "label": "Permit to Occupy (PTO)"},
    {
        "value": "signed_certificate_of_unit_acceptance",
        "label": "Signed Certificate of Unit Acceptance",
    },
)

FORM_BUILDER_TEMPLATES = (
    {
        "key": "annex_a_guest_list",
        "label": "Annex A Guest List",
        "description": "Use this app form to capture the guest list required for non-resident guests.",
        "document_type": "annex_a_guest_list",
        "group": "rental",
        "member_required": True,
        "default_signature_role": "Homeowner",
        "rule_note": ANNEX_A_GUEST_LIST_RULE_NOTE,
        "fields": (
            {"name": "homeowner_name", "label": "Homeowner's Name", "type": "text", "required": True, "prefill": "full_name"},
            {"name": "house_number", "label": "House No", "type": "text", "required": True, "prefill": "house_number"},
            {
                "name": "related_form_type",
                "label": "Related Rental Form",
                "type": "select",
                "required": True,
                "options": (
                    {"value": "clubhouse_rental", "label": "Clubhouse Rental"},
                    {"value": "basketball_court_rental", "label": "Basketball Court Rental"},
                ),
            },
            {"name": "date_of_use", "label": "Date of Use", "type": "date", "required": True},
            {"name": "event_purpose", "label": "Event Purpose", "type": "text", "required": False},
            {
                "name": "guest_list_names",
                "label": "Guest List",
                "type": "textarea",
                "required": True,
                "rows": 6,
                "placeholder": "One guest per line. Include ID note if needed.",
            },
        ),
    },
    {
        "key": "complaint_form",
        "label": "Complaint Form",
        "description": "Fill the Navona complaint form using the original HOA design.",
        "document_type": "complaint_form",
        "group": "general",
        "member_required": True,
        "default_signature_role": "Complainant",
        "rule_note": COMPLAINT_FORM_RULE_NOTE,
        "fields": (
            {
                "name": "complainant_email",
                "label": "Email Address",
                "type": "email",
                "required": False,
                "prefill": "email",
            },
            {
                "name": "complaint_type",
                "label": "Type of Complaint",
                "type": "select",
                "required": True,
                "options": (
                    {"value": "security", "label": "Security"},
                    {"value": "cleanliness_ordinances", "label": "Cleanliness and Ordinances"},
                    {"value": "accounting", "label": "Accounting"},
                    {"value": "other", "label": "Other"},
                ),
            },
            {
                "name": "last_name",
                "label": "Last Name",
                "type": "text",
                "required": True,
                "prefill": "last_name",
            },
            {
                "name": "first_name",
                "label": "First Name",
                "type": "text",
                "required": True,
                "prefill": "first_name",
            },
            {
                "name": "block_number",
                "label": "Block Number",
                "type": "text",
                "required": True,
                "prefill": "block_number",
            },
            {
                "name": "lot_number",
                "label": "Lot Number",
                "type": "text",
                "required": True,
                "prefill": "lot_number",
            },
            {
                "name": "membership_status",
                "label": "Membership Status",
                "type": "select",
                "required": True,
                "options": (
                    {"value": "good_standing", "label": "Good Standing"},
                    {"value": "delinquent", "label": "Delinquent"},
                    {
                        "value": "conditional",
                        "label": "Conditional (with Payment Plan)",
                    },
                ),
            },
            {
                "name": "complaint_details",
                "label": "Complaint Narrative",
                "type": "textarea",
                "required": True,
                "rows": 6,
                "placeholder": "Write the full complaint narrative for the form.",
            },
        ),
    },
    {
        "key": "work_permit",
        "label": "Work Permit",
        "description": "Fill the original HOA work permit form.",
        "document_type": "work_permit",
        "group": "permit",
        "member_required": True,
        "default_signature_role": "Applicant",
        "rule_note": WORK_PERMIT_RULE_NOTE,
        "fields": (
            {
                "name": "package_reference_no",
                "label": "Shared Permit Reference No",
                "type": "text",
                "required": False,
                "placeholder": "Leave blank to auto-generate the shared package reference.",
            },
            {"name": "homeowner_name", "label": "Homeowner's Name", "type": "text", "required": True, "prefill": "full_name"},
            {"name": "house_number", "label": "House Number", "type": "text", "required": True, "prefill": "house_number"},
            {"name": "email_address", "label": "Email Address", "type": "email", "required": False, "prefill": "email"},
            {"name": "contact_number", "label": "Contact Number", "type": "tel", "required": True, "prefill": "contact_number"},
            {"name": "start_date", "label": "Start Date", "type": "date", "required": True},
            {"name": "completion_date", "label": "Completion Date", "type": "date", "required": True},
            {
                "name": "work_items",
                "label": "Scope of Work",
                "type": "checkbox_group",
                "required": True,
                "options": WORK_SCOPE_OPTIONS,
            },
            {"name": "contractor_name", "label": "Contractor Name", "type": "text", "required": True},
            {"name": "contractor_company", "label": "Contractor Company", "type": "text", "required": False},
            {"name": "contractor_address", "label": "Contractor Address", "type": "text", "required": False},
            {"name": "contractor_contact_number", "label": "Contractor Contact Number", "type": "tel", "required": True},
            {"name": "contractor_email", "label": "Contractor Email", "type": "email", "required": False},
            {"name": "contractor_id_reference", "label": "Contractor ID Note", "type": "text", "required": False},
            {
                "name": "workers_list",
                "label": "Workers List",
                "type": "textarea",
                "required": False,
                "rows": 4,
                "placeholder": "One worker per line, up to 5 names.",
            },
            {
                "name": "worker_signatures",
                "label": "Worker Signature Notes",
                "type": "textarea",
                "required": False,
                "rows": 4,
                "placeholder": "One worker signature note per line, if collected.",
            },
            {
                "name": "workers_id_notes",
                "label": "Workers ID Notes",
                "type": "textarea",
                "required": False,
                "rows": 3,
                "placeholder": "List ID references or note that copies are attached.",
            },
            {
                "name": "requirements",
                "label": "Requirements Attached",
                "type": "checkbox_group",
                "required": False,
                "options": WORK_PERMIT_REQUIREMENT_OPTIONS,
            },
        ),
    },
    {
        "key": "consbond_form",
        "label": "ConsBond Form",
        "description": "Fill the original construction bond application form.",
        "document_type": "consbond_form",
        "group": "permit",
        "member_required": True,
        "default_signature_role": "Applicant",
        "rule_note": CONSBOND_FORM_RULE_NOTE,
        "fields": (
            {
                "name": "package_reference_no",
                "label": "Shared Permit Reference No",
                "type": "text",
                "required": False,
                "placeholder": "Leave blank to reuse the current permit package reference.",
            },
            {"name": "homeowner_name", "label": "Homeowner's Name", "type": "text", "required": True, "prefill": "full_name"},
            {"name": "house_number", "label": "House Number", "type": "text", "required": True, "prefill": "house_number"},
            {"name": "email_address", "label": "Email Address", "type": "email", "required": False, "prefill": "email"},
            {"name": "contact_number", "label": "Contact Number", "type": "tel", "required": True, "prefill": "contact_number"},
            {"name": "date_filed", "label": "Date Filed", "type": "date", "required": True},
            {
                "name": "work_items",
                "label": "Scope of Work",
                "type": "checkbox_group",
                "required": True,
                "options": WORK_SCOPE_OPTIONS,
            },
            {
                "name": "scope_summary",
                "label": "Summary Scope of Work",
                "type": "textarea",
                "required": False,
                "rows": 3,
                "placeholder": "Optional short summary to appear in the summary section.",
            },
            {
                "name": "requirements",
                "label": "Requirements Attached",
                "type": "checkbox_group",
                "required": False,
                "options": CONSBOND_REQUIREMENT_OPTIONS,
            },
        ),
    },
    {
        "key": "gate_pass",
        "label": "Gate Pass",
        "description": "Fill the original gate pass form.",
        "document_type": "gate_pass",
        "group": "permit",
        "member_required": True,
        "default_signature_role": "Requesting Member",
        "rule_note": GATE_PASS_RULE_NOTE,
        "fields": (
            {"name": "contractor_name", "label": "Contractor's Name", "type": "text", "required": True},
            {"name": "homeowner_name", "label": "Homeowner's Name", "type": "text", "required": True, "prefill": "full_name"},
            {"name": "house_number", "label": "House Number", "type": "text", "required": True, "prefill": "house_number"},
            {
                "name": "work_permit_number",
                "label": "Shared Permit Reference No",
                "type": "text",
                "required": False,
                "placeholder": "Leave blank to reuse the current permit package reference.",
            },
            {"name": "gate_date", "label": "Date", "type": "date", "required": True},
            {"name": "time_in", "label": "IN Time", "type": "time", "required": False},
            {"name": "time_out", "label": "OUT Time", "type": "time", "required": False},
            {
                "name": "items_manifest",
                "label": "Items Manifest",
                "type": "manifest_rows",
                "required": False,
                "max_rows": 10,
            },
        ),
    },
    {
        "key": "construction_bond_release",
        "label": "Construction Bond Release",
        "description": "Fill the original request for construction bond release form.",
        "document_type": "construction_bond_release",
        "group": "compliance",
        "member_required": True,
        "default_signature_role": "Applicant",
        "rule_note": CONSTRUCTION_BOND_RELEASE_RULE_NOTE,
        "fields": (
            {"name": "homeowner_name", "label": "Homeowner's Name", "type": "text", "required": True, "prefill": "full_name"},
            {"name": "block_number", "label": "Block", "type": "text", "required": True, "prefill": "block_number"},
            {"name": "lot_number", "label": "Lot", "type": "text", "required": True, "prefill": "lot_number"},
            {"name": "request_date", "label": "Date", "type": "date", "required": True},
            {"name": "project_title", "label": "Project", "type": "text", "required": True},
            {"name": "scope_of_work", "label": "Scope of Work", "type": "textarea", "required": True, "rows": 3},
            {"name": "construction_bond_ref_no", "label": "Construction Bond Ref No", "type": "text", "required": False},
            {"name": "construction_bond_amount", "label": "Construction Bond Amount", "type": "currency", "required": False, "minimum": 0},
            {"name": "construction_bond_date", "label": "Construction Bond Date", "type": "date", "required": False},
            {"name": "admin_fee_ref_no", "label": "Admin Fee Ref No", "type": "text", "required": False},
            {"name": "admin_fee_amount", "label": "Admin Fee Amount", "type": "currency", "required": False, "minimum": 0},
            {"name": "admin_fee_date", "label": "Admin Fee Date", "type": "date", "required": False},
            {"name": "inspection_date", "label": "Inspection Date", "type": "date", "required": False},
            {
                "name": "evaluation_result",
                "label": "Evaluation Result",
                "type": "select",
                "required": False,
                "options": (
                    {"value": "pending", "label": "Pending Evaluation"},
                    {"value": "approved", "label": "Approved for Release"},
                    {"value": "rejected", "label": "Rejected / Hold"},
                ),
            },
            {
                "name": "has_violation",
                "label": "Any Violation?",
                "type": "select",
                "required": False,
                "options": (
                    {"value": "yes", "label": "Yes"},
                    {"value": "no", "label": "No"},
                ),
            },
            {
                "name": "violation_description",
                "label": "Violation Description",
                "type": "textarea",
                "required": False,
                "rows": 3,
            },
            {"name": "penalty_amount", "label": "Penalty Amount", "type": "currency", "required": False, "minimum": 0},
            {"name": "other_deductions", "label": "Other Deductions", "type": "currency", "required": False, "minimum": 0},
            {"name": "total_amount", "label": "Total Amount", "type": "currency", "required": False, "minimum": 0},
            {"name": "amount_to_return", "label": "Amount To Return", "type": "currency", "required": False, "minimum": 0},
            {"name": "remarks", "label": "Remarks", "type": "textarea", "required": False, "rows": 3},
            {"name": "inspected_by", "label": "Inspected By", "type": "text", "required": False},
            {"name": "approved_by", "label": "Approved By", "type": "text", "required": False},
        ),
    },
    {
        "key": "parking_rental",
        "label": "Parking Rental Form",
        "description": "Fill the original pay parking rental form.",
        "document_type": "parking_rental",
        "group": "rental",
        "member_required": True,
        "default_signature_role": "Homeowner",
        "rule_note": PARKING_RENTAL_RULE_NOTE,
        "fields": (
            {"name": "homeowner_name", "label": "Homeowner's Name", "type": "text", "required": True, "prefill": "full_name"},
            {"name": "house_number", "label": "House No", "type": "text", "required": True, "prefill": "house_number"},
            {"name": "contact_number", "label": "Contact Number", "type": "tel", "required": True, "prefill": "contact_number"},
            {"name": "reservation_date", "label": "Reservation Date", "type": "date", "required": True},
            {"name": "date_of_use", "label": "Date of Use", "type": "date", "required": True},
            {
                "name": "parking_type",
                "label": "Parking Type",
                "type": "select",
                "required": True,
                "options": (
                    {"value": "daily", "label": "Daily"},
                    {"value": "monthly", "label": "Monthly"},
                ),
            },
            {
                "name": "vehicle_type",
                "label": "Vehicle Type",
                "type": "select",
                "required": True,
                "options": (
                    {"value": "car", "label": "Car"},
                    {"value": "motorcycle", "label": "Motorcycle"},
                ),
            },
            {"name": "vehicle_count", "label": "Vehicle Count", "type": "integer", "required": True, "minimum": 1},
            {"name": "registered_slot", "label": "Registered Parking Slot", "type": "text", "required": True, "prefill": "registered_parking_slot"},
        ),
    },
    {
        "key": "clubhouse_rental",
        "label": "Clubhouse Rental Form",
        "description": "Fill the original clubhouse rental form.",
        "document_type": "clubhouse_rental",
        "group": "rental",
        "member_required": True,
        "default_signature_role": "Homeowner",
        "rule_note": CLUBHOUSE_RENTAL_RULE_NOTE,
        "fields": (
            {"name": "homeowner_name", "label": "Homeowner's Name", "type": "text", "required": True, "prefill": "full_name"},
            {"name": "house_number", "label": "House No", "type": "text", "required": True, "prefill": "house_number"},
            {"name": "contact_number", "label": "Contact Number", "type": "tel", "required": True, "prefill": "contact_number"},
            {"name": "reservation_date", "label": "Reservation Date", "type": "date", "required": True},
            {"name": "date_of_use", "label": "Date of Use", "type": "date", "required": True},
            {"name": "use_time", "label": "Time", "type": "text", "required": True, "placeholder": "e.g. 2:00 PM - 7:00 PM"},
            {"name": "guest_count", "label": "Estimated No. of Guest", "type": "integer", "required": False, "minimum": 0},
            {"name": "non_resident_guest_count", "label": "Non-Resident Guests", "type": "integer", "required": False, "minimum": 0},
            {
                "name": "guest_list_attached",
                "label": "Guest List Attached?",
                "type": "select",
                "required": False,
                "options": (
                    {"value": "yes", "label": "Yes"},
                    {"value": "no", "label": "No"},
                ),
            },
            {
                "name": "guest_list_names",
                "label": "Guest List",
                "type": "textarea",
                "required": False,
                "rows": 5,
                "placeholder": "List non-resident guests, one per line.",
            },
            {"name": "purpose", "label": "Purpose", "type": "textarea", "required": True, "rows": 3},
        ),
    },
    {
        "key": "basketball_court_rental",
        "label": "Basketball Court Rental Form",
        "description": "Fill the original basketball court rental form.",
        "document_type": "basketball_court_rental",
        "group": "rental",
        "member_required": True,
        "default_signature_role": "Homeowner",
        "rule_note": BASKETBALL_RENTAL_RULE_NOTE,
        "fields": (
            {"name": "homeowner_name", "label": "Homeowner's Name", "type": "text", "required": True, "prefill": "full_name"},
            {"name": "house_number", "label": "House No", "type": "text", "required": True, "prefill": "house_number"},
            {"name": "contact_number", "label": "Contact Number", "type": "tel", "required": True, "prefill": "contact_number"},
            {"name": "reservation_date", "label": "Reservation Date", "type": "date", "required": True},
            {"name": "date_of_use", "label": "Date of Use", "type": "date", "required": True},
            {"name": "use_time", "label": "Time", "type": "text", "required": True, "placeholder": "e.g. 6:00 AM - 9:00 AM"},
            {"name": "guest_count", "label": "Estimated No. of Guest", "type": "integer", "required": False, "minimum": 0},
            {"name": "non_resident_guest_count", "label": "Non-Resident Guests", "type": "integer", "required": False, "minimum": 0},
            {
                "name": "guest_list_attached",
                "label": "Guest List Attached?",
                "type": "select",
                "required": False,
                "options": (
                    {"value": "yes", "label": "Yes"},
                    {"value": "no", "label": "No"},
                ),
            },
            {
                "name": "guest_list_names",
                "label": "Guest List",
                "type": "textarea",
                "required": False,
                "rows": 5,
                "placeholder": "List non-resident guests, one per line.",
            },
            {"name": "purpose", "label": "Purpose", "type": "textarea", "required": True, "rows": 3},
        ),
    },
    {
        "key": "tables_chairs_rental",
        "label": "Tables and Chairs Rental",
        "description": "Use this app form to track tables and chairs requests, delivery, and return.",
        "document_type": "tables_chairs_rental",
        "group": "rental",
        "member_required": True,
        "default_signature_role": "Homeowner",
        "rule_note": TABLES_CHAIRS_RENTAL_RULE_NOTE,
        "fields": (
            {"name": "homeowner_name", "label": "Homeowner's Name", "type": "text", "required": True, "prefill": "full_name"},
            {"name": "house_number", "label": "House No", "type": "text", "required": True, "prefill": "house_number"},
            {"name": "contact_number", "label": "Contact Number", "type": "tel", "required": True, "prefill": "contact_number"},
            {"name": "date_of_use", "label": "Date of Use", "type": "date", "required": True},
            {"name": "delivery_time", "label": "Delivery Time", "type": "time", "required": False},
            {"name": "return_time", "label": "Return Time", "type": "time", "required": False},
            {"name": "tables_qty", "label": "Tables", "type": "integer", "required": False, "minimum": 0},
            {"name": "chairs_qty", "label": "Chairs", "type": "integer", "required": False, "minimum": 0},
            {"name": "purpose", "label": "Purpose", "type": "textarea", "required": False, "rows": 3},
            {"name": "notes", "label": "Notes", "type": "textarea", "required": False, "rows": 3},
        ),
    },
)
