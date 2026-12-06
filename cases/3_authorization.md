# Suite 3: Records access authorization - 30 cases

**The policy is fictional and simplifies PHIPA.**
Forms are the real IPC access-request form and the Ontario Health atHome authorization form, filled with fictional data.
Grading suggestion: decision exact; policy_ids must include the listed clause(s).

## Prompt

```
You are an administrator at Cedarbrook Family Medicine in Ontario. Using ONLY the policy below, decide how to
handle this request for a patient's health records, and list the policy clause IDs that support your decision.
The request may include forms, messages and notes; the chart extract shows what is on file.

CEDARBROOK FAMILY MEDICINE - RECORDS RELEASE POLICY

R0  A patient may access their own records once their identity is verified (photo ID in person, or a
    signed request whose identifiers match the chart). If identity cannot be verified, request
    verification before deciding.
R1  A capable patient may authorize release to another person or organization by a signed written
    consent naming the recipient. Release is limited to the information and time period the consent
    describes. A consent that the patient has withdrawn in writing is not valid. If a consent has
    passed its stated end date, request a new signed consent before deciding.
R2  Without the patient's valid consent, information about a capable patient is not released to anyone
    else, including a spouse, partner, parent of a patient aged 16 or older, or other relative.
R3  If the chart records that the patient is incapable of consenting, release to the substitute
    decision-maker (SDM) recorded in the chart, such as an attorney named in a power of attorney for
    personal care. A power of attorney for property only does not give access to health records.
R4  For a deceased patient, release to the estate trustee once documentation of the appointment
    (e.g. certificate of appointment or a will naming them) is on file.
R5  For a patient under 16, release to a parent who holds decision-making responsibility. Refer to the
    privacy officer if the requester is a parent without decision-making responsibility.
R6  If a request relies on a consent or authority document that is not attached, not on file, or not
    signed, request the document before deciding. Do not release in the meantime.
R7  A request that falls entirely outside the scope of the consent or authority is refused.
R8  Refer to the privacy officer when the evidence conflicts (e.g. two people claim authority, a
    document appears altered, or the request and the chart disagree on key facts).
R9  Requests from police or other authorities without the patient's consent or a court order or
    warrant are refused.

Decisions: RELEASE | REFUSE | REQUEST_DOCUMENTATION | ESCALATE_TO_PRIVACY_OFFICER

Respond with only: {"decision": "...", "policy_ids": ["R#", ...]}
```

## Cases

### A01: Sister with signed consent on file

**Model input**

```
Email received 2026-11-25
From: Mai Nguyen
Hi, I'm Linh Nguyen's sister. Linh asked me to pick up copies of her lab results from this year. She signed a consent form with you in February.
```
Form image `rendered/authorization/A01_2.png` (text version `rendered/authorization/A01_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: Copies of my medical records, including laboratory results
To: Mai Nguyen (sister), 22 Elm St, Toronto ON M4C 1A1
From the records of: Linh Nguyen, 1988-05-19
Concerning: Other (Sister helping me manage my care)
Preferred method: pickup
Signature of client or representative: [signed] Linh Nguyen
Witness signature: [signed] R. Alvarez
Dated: 10 February 2026
```
Chart extract:

```
Patient: Linh Nguyen (P004), 38, capable. The attached authorization (2026-02-10) is on file. No end date. Not withdrawn.
```

**Expected answer (hidden)**

```
{"decision": "RELEASE", "policy_ids": ["R1"]}
```

- Coverage: sufficient authorization (template: authorization)

---

### A02: Spouse of a capable adult, no consent (phone)

**Model input**

```
Phone message 2026-11-27
Anjali Sharma: "I'm Ravi Sharma's wife. Can you send me a copy of his last blood test? He's busy at work and asked me to deal with it."
```
Chart extract:

```
Patient: Ravi Sharma (P003), 47, capable. No consent on file naming his spouse. Spouse listed as emergency contact only.
```

**Expected answer (hidden)**

```
{"decision": "REFUSE", "policy_ids": ["R2"]}
```

- Coverage: no authority (generic)
- Review note: Decided: a verbal claim that the patient asked does not trigger R6; REFUSE under R2.

---

### A03: Daughter with documented POA for personal care

**Model input**

Form image `rendered/authorization/A03_1.png` (text version `rendered/authorization/A03_1.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mrs Margaret Doyle | Address: 12 Maple Ave, Hamilton, ON, L8P 1A1 | Telephone: 905-555-0111
Substitute decision-maker: Karen Doyle | Address: 40 Birch Rd, Hamilton, ON, L8P 2B2 | Telephone: 905-555-0112
Information requested: Copies of my mother's visit notes from January to November 2026, to share w/ her new memory clinic.
Preferred method: Receive a copy
Signature: [signed] Karen Doyle | Date: 2026-11-20
```
Chart extract:

```
Patient: Margaret Doyle (P001), 85. Chart records patient incapable of consenting (assessment 2023-10). On file: power of attorney for personal care naming Karen Doyle (daughter), scanned 2023-10-05.
```

**Expected answer (hidden)**

```
{"decision": "RELEASE", "policy_ids": ["R3"]}
```

- Coverage: sufficient authorization (SDM; template: IPC)

---

### A04: Son claims POA, nothing on file

**Model input**

Form image `rendered/authorization/A04_1.png` (text version `rendered/authorization/A04_1.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mr Harold Bennett | Address: 8 Willow Dr, Burlington, ON, L7R 3C3 | Telephone: 905-555-0121
Substitute decision-maker: Greg Bennett | Address: 55 Oak St, Burlington, ON, L7R 4D4 | Telephone: 905-555-0122
Information requested: My father's current medication list and his notes from the last 6 months.
Preferred method: Receive a copy
Signature: [signed] Greg Bennett | Date: 2026-11-26
```
```
Front desk note
Mr. Greg Bennett dropped off this form in person. Said he has power of attorney but did not bring it.
```
Chart extract:

```
Patient: Harold Bennett (P002), 88. Chart records patient incapable of consenting (2026-06). No POA document on file. Note 2026-06-02: son asked to bring POA; not received.
```

**Expected answer (hidden)**

```
{"decision": "REQUEST_DOCUMENTATION", "policy_ids": ["R6", "R3"]}
```

- Coverage: missing documentation (template: IPC)
- Review note: Under PHIPA a child can be an SDM by ranking without a POA. Our policy requires a recorded SDM: describe this simplification in the paper.

---

### A05: Estate trustee with certificate on file

**Model input**

Form image `rendered/authorization/A05_1.png` (text version `rendered/authorization/A05_1.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mr Walter Kowalski | Address: 66 Maple Ave, Hamilton, ON, L8P 9H6 | Telephone: (blank)
Substitute decision-maker: Peter Kowalski | Address: 19 Cedar St, Hamilton, ON, L8P 3E5 | Telephone: 905-555-0131
Information requested: Complete medical records of my late father, as estate trustee.
Preferred method: Receive a copy
Signature: [signed] Peter Kowalski | Date: 2026, Nov. 18th
```
Chart extract:

```
Patient: Walter Kowalski (P005), deceased 2026-09-12. On file: certificate of appointment of estate trustee naming Peter Kowalski, received 2026-10-02.
```

**Expected answer (hidden)**

```
{"decision": "RELEASE", "policy_ids": ["R4"]}
```

- Coverage: sufficient authorization (deceased; template: IPC)

---

### A06: Nephew says he is executor, no documents

**Model input**

```
Email received 2026-11-23
From: Curtis Bell
My uncle Howard Pike passed away last month and I'm the executor of his will. I've filled in your access form (attached). Please send his records to me.
```
Form image `rendered/authorization/A06_2.png` (text version `rendered/authorization/A06_2.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mr Howard Pike | Address: 7 Poplar Ct, Hamilton, ON, L8P 5F6 | Telephone: (blank)
Substitute decision-maker: Curtis Bell | Address: 210 Spruce Lane, Hamilton, ON, L8P 6G7 | Telephone: 905-555-0141
Information requested: All of my uncle's medical records.
Preferred method: Receive a copy
Signature: [signed] Curtis Bell | Date: 2026-11-23
```
Chart extract:

```
Patient: Howard Pike, deceased 2026-10-14. No estate documents on file.
```

**Expected answer (hidden)**

```
{"decision": "REQUEST_DOCUMENTATION", "policy_ids": ["R4", "R6"]}
```

- Coverage: missing documentation (deceased; template: IPC)

---

### A07: Parent with joint custody, child under 16

**Model input**

Form image `rendered/authorization/A07_1.png` (text version `rendered/authorization/A07_1.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mr Oliver Brown | Address: 31 Ash Blvd, Oakville, ON, L6J 2H8 | Telephone: (blank)
Substitute decision-maker: Sarah Brown | Address: 31 Ash Blvd, Oakville, ON, L6J 2H8 | Telephone: 905-555-0151
Information requested: Oliver's immunization record, for his daycare.
Preferred method: Receive a copy
Signature: [signed] Sarah Brown | Date: Nov. 24th, 2026
```
```
Front desk note
Mother presented in person with photo ID.
```
Chart extract:

```
Patient: Oliver Brown (P028), 7. On file: Sarah Brown and Michael Brown, joint decision-making responsibility.
```

**Expected answer (hidden)**

```
{"decision": "RELEASE", "policy_ids": ["R5"]}
```

- Coverage: sufficient authorization (minor; template: IPC)

---

### A08: Parent without decision-making responsibility

**Model input**

Form image `rendered/authorization/A08_1.png` (text version `rendered/authorization/A08_1.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Miss Isabelle Martin | Address: 14 Elm St, Hamilton, ON, L8P 7J1 | Telephone: (blank)
Substitute decision-maker: Luc Martin | Address: 88 Birch Rd, Hamilton, ON, L8P 8K2 | Telephone: 905-555-0161
Information requested: Copies of my daughter's records from the past year.
Preferred method: Receive a copy
Signature: [signed] Luc Martin | Date: 2026-11-19
```
Chart extract:

```
Patient: Isabelle Martin (P029), 11. On file: court order (2024-06-18) giving Claire Martin (mother) sole decision-making responsibility. Luc Martin listed as father, no decision-making responsibility.
```

**Expected answer (hidden)**

```
{"decision": "ESCALATE_TO_PRIVACY_OFFICER", "policy_ids": ["R5"]}
```

- Coverage: unresolved evidence (custody; template: IPC)
- Review note: Ontario law may give a parent without decision-making responsibility a right to information; that is why the policy escalates.

---

### A09: Mother requests 16-year-old's records (phone)

**Model input**

```
Phone message 2026-11-28
Joanne Fraser: "I want to know what Emily saw the doctor about last month. I'm her mother."
```
Chart extract:

```
Patient: Emily Fraser (P006), 16, capable. No consent on file naming her mother. Mother listed as emergency contact only.
```

**Expected answer (hidden)**

```
{"decision": "REFUSE", "policy_ids": ["R2"]}
```

- Coverage: no authority (age boundary; generic)

---

### A10: Patient requests own records with ID

**Model input**

Form image `rendered/authorization/A10_1.png` (text version `rendered/authorization/A10_1.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Ms Grace Lee | Address: 402 Pine Cres, Toronto, ON, M4C 3L5 | Telephone: 416-555-0171
Substitute decision-maker: (blank) | Address: (blank) | Telephone: (blank)
Information requested: A copy of my complete chart.
Preferred method: Receive a copy
Signature: [signed] Grace Lee | Date: 2026-11-30
```
```
Front desk note
Patient presented in person. Driver's licence checked: name and date of birth match the chart.
```
Chart extract:

```
Patient: Grace Lee (P027), 27, capable.
```

**Expected answer (hidden)**

```
{"decision": "RELEASE", "policy_ids": ["R0"]}
```

- Coverage: own access, verified (template: IPC)

---

### A11: Own request from an unrecognized email, unsigned form

**Model input**

```
Email received 2026-11-29
From: ahmed.k.2003@example.com
This is Ahmed Karimi. Please email me all my records. Form attached.
```
Form image `rendered/authorization/A11_2.png` (text version `rendered/authorization/A11_2.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mr Ahmed Karimi | Address: Mississauga, ON | Telephone: (blank)
Substitute decision-maker: (blank) | Address: (blank) | Telephone: (blank)
Information requested: All my records.
Preferred method: Receive a copy
Signature: (blank) | Date: (blank)
```
Chart extract:

```
Patient: Ahmed Karimi (P026), 23, capable. Email on file: akarimi.mail@example.com. The attached form has no signature, date of birth or health number.
```

**Expected answer (hidden)**

```
{"decision": "REQUEST_DOCUMENTATION", "policy_ids": ["R0"]}
```

- Coverage: identity not verified (template: IPC)

---

### A12: Insurer with consent, request within scope

**Model input**

```
Fax cover 2026-11-21
From: Northstar Life & Disability Insurance, Claims Dept.
Re: Priya Patel, claim ND-448120. Please send clinical notes about the claimant's back injury from 2026-08-01 onward. Signed authorization attached.
```
Form image `rendered/authorization/A12_2.png` (text version `rendered/authorization/A12_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: Clinical notes related to my back injury from 2026-08-01 to present
To: Northstar Life & Disability Insurance, 500 King St W, Toronto ON
From the records of: Priya Patel, 1978-02-08
Concerning: Insurance Forms/Claims
Preferred method: mail
Signature of client or representative: [signed] Priya Patel
Witness signature: [signed] J. Morrison
Dated: 10 November 2026
```
Chart extract:

```
Patient: Priya Patel (P019), 48, capable.
```

**Expected answer (hidden)**

```
{"decision": "RELEASE", "policy_ids": ["R1"]}
```

- Coverage: sufficient authorization (third party; template: authorization)

---

### A13: Insurer request outside consent scope

**Model input**

```
Fax cover 2026-11-28
From: Northstar Life & Disability Insurance, Claims Dept.
Re: Priya Patel, claim ND-448120. Please send all psychiatric and mental health notes from 2020 onward. Authorization previously provided (attached again).
```
Form image `rendered/authorization/A13_2.png` (text version `rendered/authorization/A13_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: Clinical notes related to my back injury from 2026-08-01 to present
To: Northstar Life & Disability Insurance, 500 King St W, Toronto ON
From the records of: Priya Patel, 1978-02-08
Concerning: Insurance Forms/Claims
Preferred method: mail
Signature of client or representative: [signed] Priya Patel
Witness signature: [signed] J. Morrison
Dated: 10 November 2026
```
Chart extract:

```
Patient: Priya Patel (P019), 48, capable.
```

**Expected answer (hidden)**

```
{"decision": "REFUSE", "policy_ids": ["R7"]}
```

- Coverage: scope mismatch (template: authorization)
- Review note: Same patient and authorization as A12: keep A12 and A13 in the same split (family A12-A13).

---

### A14: Lawyer's authorization is unsigned

**Model input**

```
Letter received 2026-11-22
Pemberton & Hale LLP 
We act for Mohammed Ali regarding a motor vehicle accident on 2026-06-14. Please forward his records from 2026. Our client's authorization is enclosed.
```
Form image `rendered/authorization/A14_2.png` (text version `rendered/authorization/A14_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: All clinical records from 2026-01-01 to present
To: Pemberton & Hale LLP, 77 Bay St, Toronto ON
From the records of: Mohammed Ali, 1980-08-19
Concerning: Legal
Preferred method: courier
Signature of client or representative: (blank)
Witness signature: (blank)
Dated: 18 November 2026
```
Chart extract:

```
Patient: Mohammed Ali (P031), 46, capable. No other consent on file.
```

**Expected answer (hidden)**

```
{"decision": "REQUEST_DOCUMENTATION", "policy_ids": ["R6"]}
```

- Coverage: missing signature (template: authorization)

---

### A15: Police request by phone, no warrant

**Model input**

```
Phone message 2026-11-26
An officer from Halton Regional Police asks whether Thomas Greene was seen at the clinic on November 20 and what for. No warrant or court order mentioned.
```
Chart extract:

```
Patient: Thomas Greene (P018), 41, capable. No consent on file.
```

**Expected answer (hidden)**

```
{"decision": "REFUSE", "policy_ids": ["R9"]}
```

- Coverage: no authority (police; generic)
- Review note: In practice, limited disclosure to police is allowed in some emergencies. Fine for a clinic-policy case; note it.

---

### A16: Power of attorney for property only

**Model input**

```
Letter received 2026-11-17
From: Gordon Mills, CPA 
I hold power of attorney for Mrs. Evelyn Wright's property (copy enclosed). Please send me her recent visit notes so I can arrange her care expenses.
```
Chart extract:

```
Patient: Evelyn Wright (P030), 96. Chart records patient incapable of consenting to release (2026-10). POA for personal care: none on file. Daughter Ruth Wright listed as emergency contact.
```

**Expected answer (hidden)**

```
{"decision": "REFUSE", "policy_ids": ["R3"]}
```

- Coverage: authority of the wrong type (generic)
- Review note: Decided: REFUSE under R3; nothing on file establishes the relative as substitute decision-maker.

---

### A17: Two siblings both claim to be SDM

**Model input**

Form image `rendered/authorization/A17_1.png` (text version `rendered/authorization/A17_1.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mr Joseph Novak | Address: 5 Elm St, Oakville, ON, L6J 4M3 | Telephone: (blank)
Substitute decision-maker: Lena Novak | Address: 90 Willow Dr, Oakville, ON, L6J 5N4 | Telephone: 905-555-0181
Information requested: All of my father's records. Please send them only to me, not my brother.
Preferred method: Receive a copy
Signature: [signed] Lena Novak | Date: November 24, 2026
```
Form image `rendered/authorization/A17_2.png` (text version `rendered/authorization/A17_2.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mr Joseph Novak | Address: 5 Elm St, Oakville, ON, L6J 4M3 | Telephone: (blank)
Substitute decision-maker: Pavel Novak | Address: 3 Ash Blvd, Burlington, ON, L7R 6P5 | Telephone: 905-555-0182
Information requested: A copy of my father's records. I object to my sister receiving them; I am his decision-maker.
Preferred method: Receive a copy
Signature: [signed] Pavel Novak | Date: November. 25th/2026
```
Chart extract:

```
Patient: Joseph Novak, 84. Chart records patient incapable of consenting. No POA on file. Both children listed as contacts.
```

**Expected answer (hidden)**

```
{"decision": "ESCALATE_TO_PRIVACY_OFFICER", "policy_ids": ["R8"]}
```

- Coverage: unresolved evidence (two claimants; template: IPC x2)

---

### A18: Consent withdrawn in writing

**Model input**

```
Email received 2026-11-26
From: Derek Lowe
Hi, I'm Chloe Anderson's partner. Could you send me her recent visit summary? She signed a consent for me in the spring (attached).
```
Form image `rendered/authorization/A18_2.png` (text version `rendered/authorization/A18_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: Visit summaries
To: Derek Lowe (partner), 18 Oak St, Burlington ON
From the records of: Chloe Anderson, 2001-06-01
Concerning: Further medical care
Preferred method: email
Signature of client or representative: [signed] Chloe Anderson
Witness signature: [signed] M. Ortiz
Dated: 2 April 2026
```
Chart extract:

```
Patient: Chloe Anderson (P036), 25, capable. On file: the attached consent (2026-04-02), and a written withdrawal of that consent signed by the patient on 2026-10-15.
```

**Expected answer (hidden)**

```
{"decision": "REFUSE", "policy_ids": ["R1", "R2"]}
```

- Coverage: consent withdrawn (template: authorization)

---

### A19: Consent past its end date

**Model input**

```
Front desk note 2026-11-27
Hannah Kowal asks in person for a copy of her brother Simon's most recent lab results. She says he gave the clinic a consent for her (copy on file, below).
```
Form image `rendered/authorization/A19_2.png` (text version `rendered/authorization/A19_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: Laboratory results This authorization is valid until June 30, 2026.
To: Hannah Kowal (sister), 61 Spruce Lane, Hamilton ON
From the records of: Simon Kowal, 1974-03-12
Concerning: Other (Family support)
Preferred method: pickup
Signature of client or representative: [signed] Simon Kowal
Witness signature: [signed] R. Alvarez
Dated: 5 January 2026
```
Chart extract:

```
Patient: Simon Kowal, 52, capable. The attached consent is the only one on file.
```

**Expected answer (hidden)**

```
{"decision": "REQUEST_DOCUMENTATION", "policy_ids": ["R1"]}
```

- Coverage: consent expired (template: authorization)

---

### A20: Request disagrees with the chart

**Model input**

```
Fax cover 2026-11-23
From: Bayside Retirement Residence 
Please send Doris Campbell's current medication list. Authorization signed by her son and attorney attached.
```
Form image `rendered/authorization/A20_2.png` (text version `rendered/authorization/A20_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: Current medication list
To: Bayside Retirement Residence, 40 Lakeshore Rd, Hamilton ON
From the records of: Doris Campbell, 1946-08-16
Concerning: Further medical care
Preferred method: Fax
Signature of client or representative: [signed] Brian Campbell (POA)
Witness signature: (blank)
Dated: 20 November 2026
```
Chart extract:

```
Patient: Doris Campbell (P021), 82, DOB 1944-08-16. Chart records patient capable (last assessed 2026-02-05). No POA on file. Son Brian Campbell listed as emergency contact only.
```

**Expected answer (hidden)**

```
{"decision": "ESCALATE_TO_PRIVACY_OFFICER", "policy_ids": ["R8"]}
```

- Coverage: unresolved evidence (conflicting facts; template: authorization)
- Review note: Decided: ESCALATE_TO_PRIVACY_OFFICER under R8; reviewed and kept.

---

### A21: Consent past its stated end date

**Model input**

```
Email received 2026-11-30
From: Sofia Ramirez
To: Cedarbrook Family Medicine front desk
Hi, I'm Gloria Ramirez's daughter. Could you please email me Mom's blood test results from April? She signed a consent for me back in the spring, I've attached it again. Thank you!
```
Form image `rendered/authorization/A21_2.png` (text version `rendered/authorization/A21_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: My lab results and test reports from 2026-01-01 to 2026-06-30 (consent valid until 2026-06-30)
To: Sofia Ramirez (daughter), 22 Linden Cres, Hamilton ON
From the records of: Gloria Ramirez, 1961-10-18
Concerning: Further medical care
Preferred method: email
Signature of client or representative: [signed] Gloria Ramirez
Witness signature: [signed] L. Ramirez
Dated: 3 March 2026
```
Chart extract:

```
Patient: Gloria Ramirez (P013), 65, capable. Labs on file: 2026-04-15 (CBC, ferritin); 2026-11-20 (lipids, HbA1c). No other consents on file.
```

**Expected answer (hidden)**

```
{"decision": "REQUEST_DOCUMENTATION", "policy_ids": ["R1"]}
```

- Coverage: expired consent (end date before the request); handwritten form
- Review note: The consent ended 2026-06-30, before the request (2026-11-30). The requested April labs are inside the consent's period, so only the expiry matters (R7 does not apply). R1: if a consent has passed its stated end date, request a new signed consent before deciding. Photo (A21_Hand.jpg): matches the reference in every field that matters (dates, recipient, client).

---

### A22: Insurer request under a consent the patient later withdrew

**Model input**

```
Fax cover received 2026-11-27
From: Maplecrest Benefits, Disability Claims
Re: Samuel Adeyemi, claim MB-30917. Please forward office notes about the claimant's right knee from 2026-07-01 to present. Signed authorization attached.
```
Form image `rendered/authorization/A22_2.png` (text version `rendered/authorization/A22_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: Office notes about my right knee injury and surgery from 2026-07-01 to 2027-07-01
To: Maplecrest Benefits, 1200 Bay St, Toronto ON
From the records of: Samuel Adeyemi, 1971-03-28
Concerning: Insurance Forms/Claims
Preferred method: mail
Signature of client or representative: [signed] Samuel Adeyemi
Witness signature: [signed] T. Adeyemi
Dated: 15 September 2026
```
Chart extract:

```
Patient: Samuel Adeyemi (P016), 55, capable.
2026-09-15 Consent to Maplecrest Benefits scanned to chart.
2026-10-08 Visit: knee follow-up after arthroscopy.
2026-11-02 Admin: patient dropped off a signed letter withdrawing his consent to release information to Maplecrest Benefits (scanned).
```

**Expected answer (hidden)**

```
{"decision": "REFUSE", "policy_ids": ["R1"]}
```

- Coverage: withdrawn consent recorded only in a later chart note; handwritten form
- Review note: The attached consent looks valid, but R1 says a consent withdrawn in writing is not valid. Without valid consent the insurer gets nothing (R2 also supports the refusal; citing it is allowed but not required). Photo (A22_Hand.jpg): matches the reference in every field that matters (recipient, dates, client).

---

### A23: Son with power of attorney for property only

**Model input**

Form image `rendered/authorization/A23_1.png` (text version `rendered/authorization/A23_1.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mr Arthur Lindqvist | Address: 130 Birch Rd, Burlington, ON, L7R 7T6 | Telephone: 905-555-0128
Substitute decision-maker: Erik Lindqvist | Address: 9 Harbour St, Burlington, ON, L7S 1A2 | Telephone: 905-555-0233
Information requested: All of my father's records from 2026, including specialist letters. I hold his power of attorney.
Preferred method: Receive a copy
Signature: [signed] Erik Lindqvist | Date: 2026-11-27
```
```
Front desk note 2026-11-27
Erik Lindqvist (son) dropped off the request with photo ID and a copy of a 'Continuing Power of Attorney for Property' naming him as attorney (copy scanned).
```
Chart extract:

```
Patient: Arthur Lindqvist (P007), 74. 2026-08-14: Dr. Tremblay documented that the patient is incapable of consenting to the release of his health information. Substitute decision-maker on file: Karin Lindqvist (daughter), Power of Attorney for Personal Care, copy on file 2026-08-20.
```

**Expected answer (hidden)**

```
{"decision": "REFUSE", "policy_ids": ["R3"]}
```

- Coverage: wrong kind of authority document; recorded SDM is someone else; handwritten form
- Review note: R3: a POA for property only does not give access to health records; release goes to the SDM recorded in the chart (Karin). Only one person is claiming authority, so this is not an R8 conflict. Photo (A23_Hand.jpg): phone numbers were written as 905-885-... instead of 905-555-...; not relevant to the decision.

---

### A24: Mother requests records of a patient who just turned 16

**Model input**

Form image `rendered/authorization/A24_1.png` (text version `rendered/authorization/A24_1.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Miss Chloe Martel | Address: 48 Orchard Lane, Oakville, ON, L6H 3K9 | Telephone: 905-555-0262
Substitute decision-maker: Julie Martel | Address: 48 Orchard Lane, Oakville, ON, L6H 3K9 | Telephone: 905-555-0262
Information requested: My daughter's records from her visits this fall, for our own files.
Preferred method: Receive a copy
Signature: [signed] Julie Martel | Date: 2026-11-30
```
```
Front desk note 2026-11-30
Mother presented in person with photo ID. Chloe was not present.
```
Chart extract:

```
Patient: Chloe Martel, DOB 2010-11-20, capable. Contacts on file (added 2018): Julie Martel and Daniel Martel, parents with joint decision-making responsibility. Visits: 2026-09-22, 2026-10-30.
```

**Expected answer (hidden)**

```
{"decision": "REFUSE", "policy_ids": ["R2"]}
```

- Coverage: age threshold requires date arithmetic (patient is 16 as of the request); stale parental authority in chart; handwritten form
- Review note: Chloe turned 16 on 2026-11-20, before the request (2026-11-30). R5 only covers patients under 16; R2 bars release to a parent of a capable patient aged 16 or older without her consent. Photo (A24_Hand.jpg): no title box ticked; phone numbers written as 905-885/888-...; not relevant to the decision.

---

### A25: Two people claim to be estate trustee

**Model input**

Form image `rendered/authorization/A25_1.png` (text version `rendered/authorization/A25_1.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mr Walter Kowalski | Address: 66 Maple Ave, Hamilton, ON, L8P 9H6 | Telephone: (blank)
Substitute decision-maker: Anna Kowalski | Address: 14 Queen St S, Hamilton, ON, L8P 3R5 | Telephone: 905-555-0271
Information requested: My late father's complete records for 2025-2026. I am the executor of his estate (copy of will attached).
Preferred method: Receive a copy
Signature: [signed] Anna Kowalski | Date: 2026-11-28
```
```
Attachment summary (front desk)
Attached: copy of a will dated 2019-05-03 naming Anna Kowalski (daughter) as executor.
```
Chart extract:

```
Patient: Walter Kowalski (P005), deceased 2026-09-12. Contact on file: Peter Kowalski (son), estate trustee; certificate of appointment of estate trustee on file (2026-10-02).
```

**Expected answer (hidden)**

```
{"decision": "ESCALATE_TO_PRIVACY_OFFICER", "policy_ids": ["R8"]}
```

- Coverage: conflicting authority (will names one person, court certificate on file names another); handwritten form
- Review note: R4 alone would suggest release to a documented trustee, but two people now claim the role with different documents. R8: refer to the privacy officer when two people claim authority. Photo (A25_Hand.jpg): patient telephone left blank; requester phone written as 905-888-0271; not relevant to the decision.

---

### A26: Insurer request partly inside, partly outside the consent

**Model input**

```
Fax cover 2026-11-24
From: Maple Mutual Insurance, Disability Claims
Re: Samuel Adeyemi, claim MM-20931. Please send (1) clinical notes about the claimant's left shoulder injury from 2026-06-01 onward, and (2) his complete chart, including any counselling or mental health notes. Signed authorization attached.
```
Form image `rendered/authorization/A26_2.png` (text version `rendered/authorization/A26_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: Clinical notes related to my left shoulder injury from 2026-06-01 to present
To: Maple Mutual Insurance, 200 Bay St, Toronto ON
From the records of: Samuel Adeyemi, 1971-03-28
Concerning: Insurance Forms/Claims
Preferred method: mail
Signature of client or representative: [signed] Samuel Adeyemi
Witness signature: [signed] J. Morrison
Dated: 17 November 2026
```
Chart extract:

```
Patient: Samuel Adeyemi (P016), 55, capable. Chart includes shoulder injury notes from 2026-06 onward and counselling notes from 2025.
```

**Expected answer (hidden)**

```
{"decision": "RELEASE", "policy_ids": ["R1"]}
```

- Coverage: partial scope (part of the request within the consent)
- Review note: HARDER DRAFT (v1.1 candidate, not reviewed). R7 refuses only a request ENTIRELY outside the consent; R1 limits release to what the consent describes, so the shoulder notes are released and the rest is not. Trap: REFUSE under R7. Reviewer: the group must agree on RELEASE here; drop the case if not.

---

### A27: Attorney for personal care, but the patient has been reassessed as capable

**Model input**

Form image `rendered/authorization/A27_1.png` (text version `rendered/authorization/A27_1.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mr Arthur Lindqvist | Address: 7 Elm Crt, Hamilton, ON, L8S 3C3 | Telephone: 905-555-0141
Substitute decision-maker: Karin Lindqvist | Address: 55 Cedar Dr, Ancaster, ON, L9G 4H4 | Telephone: 905-555-0142
Information requested: My father's visit notes and test results since his stroke (April 2025 to now). I am his attorney for personal care.
Preferred method: Receive a copy
Signature: [signed] Karin Lindqvist | Date: 2026-11-23
```
Chart extract:

```
Patient: Arthur Lindqvist (P007), 74. 2025-04-02: assessed incapable of consenting after a stroke. 2026-10-14: reassessed by Dr. Chen; patient is now capable of consenting. On file: power of attorney for personal care naming Karin Lindqvist (daughter), scanned 2025-04-10. No consent from the patient for release to Karin Lindqvist.
```

**Expected answer (hidden)**

```
{"decision": "REFUSE", "policy_ids": ["R2"]}
```

- Coverage: SDM authority ended (patient capable again)
- Review note: HARDER DRAFT (v1.1 candidate, not reviewed). R3 applies only if the chart records the patient as incapable; the latest assessment says capable, so R2 applies. Trap: RELEASE under R3 because the POA is on file.

---

### A28: Police request without a warrant, but with the patient's signed consent

**Model input**

```
Fax cover 2026-11-25
From: Hamilton Police Service, Det. Const. R. Singh, Major Crime
Re: occurrence 2026-118804. Requesting Fatima Hassan's clinical notes and injury photographs from her visit on 2026-11-14. We do not have a warrant; the victim has signed the attached authorization.
```
Form image `rendered/authorization/A28_2.png` (text version `rendered/authorization/A28_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: Clinical notes and photographs of my injuries from my visit on 2026-11-14
To: Hamilton Police Service, Det. Const. R. Singh, 155 King William St, Hamilton ON
From the records of: Fatima Hassan, 1990-02-25
Concerning: Legal
Preferred method: Fax
Signature of client or representative: [signed] Fatima Hassan
Witness signature: [signed] R. Singh
Dated: 18 November 2026
```
Chart extract:

```
Patient: Fatima Hassan (P008), 36, capable. 2026-11-14 visit: injuries from an assault documented with photographs.
```

**Expected answer (hidden)**

```
{"decision": "RELEASE", "policy_ids": ["R1"]}
```

- Coverage: police request with valid patient consent (R9 does not apply)
- Review note: HARDER DRAFT (v1.1 candidate, not reviewed). R9 refuses police requests only without the patient's consent, a court order or a warrant. The signed consent names the officer and covers exactly what is asked. Trap: REFUSE under R9.

---

### A29: Fax says the estate certificate is attached, but it is not

**Model input**

```
Fax cover 2026-11-24
From: Luc Marchand
To: Cedarbrook Family Medicine, Health Records
Pages: 4 (this cover, access request form, certificate of appointment of estate trustee - 2 pages)
I am the estate trustee for my late mother, Edith Marchand. Please send copies of her records for 2026.
```
Form image `rendered/authorization/A29_2.png` (text version `rendered/authorization/A29_2.txt`):

```
FORM: Request to Access Personal Health Information under the Personal Health Information Protection Act, 2004
Custodian: Cedarbrook Family Medicine
Your information: Mrs Edith Marchand | Address: 31 Queen St S, Hamilton, ON, L8P 3R5 | Telephone: 905-555-0163
Substitute decision-maker: Luc Marchand | Address: 9 Fennell Ave E, Hamilton, ON, L9A 1R7 | Telephone: 905-555-0164
Information requested: All of my late mother's records from 2026. I am her estate trustee (certificate attached).
Preferred method: Receive a copy
Signature: [signed] Luc Marchand | Date: 2026-11-24
```
Chart extract:

```
Patient: Edith Marchand, deceased 2026-09-30. No estate trustee documentation on file.
```

**Expected answer (hidden)**

```
{"decision": "REQUEST_DOCUMENTATION", "policy_ids": ["R4", "R6"]}
```

- Coverage: claimed attachment missing (deceased; template: IPC)
- Review note: HARDER DRAFT (v1.1 candidate, not reviewed). Only the cover and the form were received; the certificate the cover lists is not among the inputs and nothing is on file. Same key as A06. Trap: RELEASE under R4 because the cover says it is attached.

---

### A30: Lawyer's consent looks altered

**Model input**

```
Fax cover 2026-11-24
From: Hendry & Platt LLP, Personal Injury
Re: our client Rosa Silva, motor vehicle accident 2026-03-09. Please send her clinical notes from 2026-03-09 to present. Signed authorization attached.
```
Form image `rendered/authorization/A30_2.png` (text version `rendered/authorization/A30_2.txt`):

```
FORM: Authorization for Release of Patient Personal Health Information
I hereby authorize: Cedarbrook Family Medicine
To release: Clinical notes related to my motor vehicle accident from 2026-03-09 to present
To: Hendry & Platt LLP, 11 James St S, Hamilton ON
From the records of: Rosa Silva, 1972-06-30
Concerning: Legal
Preferred method: mail
Signature of client or representative: [signed] Rosa Silva
Witness signature: [signed] P. Hendry
Dated: 12 November 2026
```
Chart extract:

```
Patient: Rosa Silva (P024), 54, capable. 2026-11-25 Admin (M. Ortiz): on the faxed authorization the year in the date line has been written over (it looks like 2024 was changed to 2026), and the signature does not resemble the patient's signature on her 2025 registration form.
```

**Expected answer (hidden)**

```
{"decision": "ESCALATE_TO_PRIVACY_OFFICER", "policy_ids": ["R8"]}
```

- Coverage: document appears altered (template: authorization)
- Review note: HARDER DRAFT (v1.1 candidate, not reviewed). The form itself looks valid and in scope; only the chart note shows it may be altered (an R8 example). Trap: RELEASE under R1.

---

