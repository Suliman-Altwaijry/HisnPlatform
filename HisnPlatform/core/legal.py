"""Text of the public Terms and Privacy pages, shown by ``core/legal.html``.

Every statement must match what HISN really does. When a feature changes what is collected, shared or
deleted, change the text here and ``UPDATED``; when the terms change, also change
``MOYASAR_TERMS_VERSION``, because each checkout records the version the customer accepted.
"""
from dataclasses import dataclass
from datetime import date

from django.utils.translation import gettext_lazy as _

UPDATED = date(2026, 12, 24)


@dataclass(frozen=True)
class Section:
    slug: str
    title: str
    text: tuple = ()
    items: tuple = ()  # (label, text) pairs; the label may be empty
    closing: tuple = ()
    show_contact: bool = False


@dataclass(frozen=True)
class Document:
    title: str
    intro: str
    sections: tuple
    updated: date = UPDATED


TERMS = Document(
    title=_("Terms of Service"),
    intro=_("These terms are the agreement between you and HISN when you use our website, workspaces, browser "
            "extension and consultant marketplace. Please read them before you create an account or pay."),
    sections=(
        Section("accepting", _("Accepting these terms"), text=(
            _("By creating an account, joining a workspace or paying for a plan, you accept these terms. If you do "
              "not agree with them, please do not use HISN."),
            _("You must be at least 18 years old. If you use HISN for a company, you confirm that you are allowed to "
              "accept these terms on its behalf."),
        )),
        Section("service", _("What HISN does"), text=(
            _("HISN checks the public settings of your website and email, explains what it finds, tracks the fixes "
              "and connects you with independent security consultants. The features you get depend on your plan."),
            _("HISN supports your security work but does not replace it. No check finds every problem, and a score or "
              "a clean report is not a guarantee of safety, a certificate or proof of compliance."),
        )),
        Section("account", _("Your account"), items=(
            ("", _("Give correct details and keep them up to date.")),
            ("", _("Keep your password and recovery codes private. We recommend turning on two-step sign-in.")),
            ("", _("Tell us at once if you think someone else has used your account.")),
            ("", _("The workspace owner chooses who joins, what they can do and which services are connected, and is "
                   "responsible for how members use HISN.")),
        )),
        Section("acceptable-use", _("Acceptable use"), text=(_("You agree not to:"),), items=(
            ("", _("scan or test a domain or system without its owner's permission;")),
            ("", _("send phishing simulations to people outside your organization;")),
            ("", _("break into, overload or misuse HISN, or get around the limits of your plan;")),
            ("", _("post content that is unlawful, misleading or abusive;")),
            ("", _("resell HISN or share an account without our written agreement.")),
        ), closing=(
            _("We may limit or suspend an account that breaks these rules or puts others at risk. When we can, we tell "
              "you first."),
        )),
        Section("security-testing", _("Security tests and phishing simulations"), text=(
            _("Penetration tests run only on domains you have verified, within the scope and time window you sign. By "
              "signing, you confirm that you have the right to authorize the test. Testing can slow or disturb a "
              "system, so keep a current backup."),
            _("Before a phishing simulation, inform your employees as your company policy and the law require. You are "
              "responsible for who you include and how you use the results."),
        )),
        Section("connected-services", _("Connected services"), text=(
            _("When you connect Microsoft 365, Google Workspace, Cloudflare or another service, you allow HISN to use "
              "the access you approve. You can disconnect it at any time. That service's own terms also apply."),
            _("Configuration checks only read. Email protection can also flag, quarantine or block messages, but only "
              "after the workspace owner chooses that mode and an administrator approves the access."),
            _("Automatic detection can miss a harmful message or stop a safe one. Review what it finds and keep your "
              "other protections on."),
        )),
        Section("payment", _("Plans, payment and cancellation"), items=(
            ("", _("Prices are in Saudi riyals and are shown before you pay. Moyasar takes the payment on its own page; "
                   "HISN does not collect your card details.")),
            ("", _("Paid plans renew every month until you cancel.")),
            ("", _("You can cancel at any time in Billing. You keep the plan until the end of the paid month, then the "
                   "workspace moves to Free. We do not refund part of a month unless the law requires it.")),
            ("", _("If a renewal payment fails, paid features may stop until it is paid.")),
            ("", _("We tell you before a new price applies to your subscription.")),
        )),
        Section("consultants", _("Consultants"), text=(
            _("Consultants on HISN are independent professionals, not HISN employees. We review their profiles before "
              "companies can see them, but each consultant is responsible for their own advice and work."),
        ), items=(
            ("", _("You pay the consultant's fixed quote through HISN. HISN keeps a commission and pays the rest to the "
                   "consultant after the work is closed.")),
            ("", _("If something goes wrong, open a dispute in the ticket before you confirm the work. HISN reviews it "
                   "and may release the payment, refund part of it or refund all of it.")),
            ("", _("Keep payment for the work on HISN. We may remove content or accounts that try to move it "
                   "elsewhere.")),
            ("", _("Reviews must be honest and based on real work. We may hide or remove reviews and replies that break "
                   "these terms.")),
        )),
        Section("ownership", _("Your data and our property"), text=(
            _("Your data stays yours. You allow HISN to use it to run, protect and support the service, as the Privacy "
              "Policy explains."),
            _("HISN's name, design, software and guides belong to HISN or its licensors. You may use the reports made "
              "for your workspace in your business and share them with your advisers."),
        )),
        Section("availability", _("Availability"), text=(
            _("We work to keep HISN available and correct, but we provide it as it is. It may stop for maintenance, "
              "faults or reasons outside our control. If we remove an important part of a paid plan, we tell you in "
              "advance."),
        )),
        Section("liability", _("Liability"), text=(
            _("As far as the law allows, HISN is not liable for indirect losses such as lost profit, lost data or lost "
              "business, or for attacks and outages caused by others. Our total liability for a claim is limited to "
              "the amount you paid HISN in the 12 months before it."),
            _("Nothing in these terms limits a right or a liability that the law does not allow us to limit."),
        )),
        Section("ending", _("Ending your use"), text=(
            _("You can stop using HISN at any time. After cancelling any paid plan, the workspace owner can delete the "
              "workspace in its settings or ask us to do it."),
            _("We may close an account that seriously or repeatedly breaks these terms. The parts about payment, "
              "ownership and liability continue after an account closes."),
        )),
        Section("law", _("Law and disputes"), text=(
            _("The laws of the Kingdom of Saudi Arabia apply to these terms. Please contact us first so we can try to "
              "solve the problem together. If we cannot, the competent courts in Saudi Arabia decide."),
            _("If the Arabic and English versions differ, the Arabic version applies."),
        )),
        Section("changes", _("Changes and contact"), text=(
            _("We may update these terms. The date and version at the top show which text is current, and we tell you "
              "about important changes before they apply."),
        ), show_contact=True),
    ),
)


PRIVACY = Document(
    title=_("Privacy Policy"),
    intro=_("This policy explains what personal data HISN collects, why we use it, who we share it with and the "
            "choices you have. The Saudi Personal Data Protection Law (PDPL) applies to this data."),
    sections=(
        Section("responsibility", _("Who is responsible for your data"), text=(
            _("HISN is responsible for the data of its website, accounts, billing and consultant marketplace."),
            _("When a company uses HISN to protect its domains, mailboxes and employees, the company decides what is "
              "processed and HISN processes it on the company's behalf. If your employer uses HISN, please contact "
              "your employer first."),
        )),
        Section("collection", _("What we collect"), items=(
            (_("Account"), _("name, email, alert and sign-in security settings, and your password, which is stored only "
                             "in a hashed form that we cannot read.")),
            (_("Company workspace"), _("company name, members and their roles, domains, check results, reports and an activity "
                             "log.")),
            (_("Connected services"), _("the access you approve and the settings we read with it.")),
            (_("Email protection"), _("the mailbox, sender, subject, time and result of each checked message. We read "
                                      "the message itself to check it, but we do not store its body.")),
            (_("Messages you submit for review"), _("we analyze the text in memory and discard it. We keep only the "
                                                    "warning signs and the case history.")),
            (_("Phishing simulations"), _("the names, work emails and departments your company adds, and whether each "
                                          "person opened, clicked or reported the test.")),
            (_("Breach alerts"), _("the email addresses on your domain that appear in known data breaches, and the "
                                   "types of data exposed.")),
            (_("Browser extension"), _("a device name, a daily count of checks and the site's address, such as "
                                       "example.com. We check the address and do not keep a list of visited sites. The "
                                       "extension never sends the page or what people type.")),
            (_("Consultants"), _("profile, photo, qualifications, ratings and the bank details needed to pay you.")),
            (_("Consultations and contact"), _("the messages, quotes, disputes and requests you send us or a "
                                               "consultant.")),
            (_("Payments"), _("plan, amount, status and payment reference. Moyasar collects the card details, not "
                              "HISN.")),
            (_("Security records"), _("IP address, browser type and sign-in attempts, and the name, time and IP address "
                                      "of the person who signs a penetration test.")),
        )),
        Section("use", _("How we use it"), items=(
            ("", _("to run the service, including checks, alerts, reports and consultations;")),
            ("", _("to process payments and pay consultants;")),
            ("", _("to protect accounts and prevent abuse;")),
            ("", _("to send service messages. You can turn off alert and summary emails in your alert settings;")),
            ("", _("to answer you, fix problems and improve HISN;")),
            ("", _("to meet our legal duties.")),
        ), closing=(
            _("We rely on our agreement with you, your consent, our legal duties and our legitimate interest in keeping "
              "HISN secure. We do not sell personal data or use it for advertising."),
        )),
        Section("ai", _("Artificial intelligence"), text=(
            _("Some features use an outside AI provider, DeepSeek. In a company workspace, AI stays off until the owner "
              "turns it on in the workspace settings. We then send only:"),
        ), items=(
            (_("Reports and explanations"), _("the check results and the technical facts behind them, such as public DNS "
                                              "records, which can contain domain names and a contact email address.")),
            (_("Email protection"), _("warning-sign codes, the sender's domain and the number of links and attachments, "
                                      "never the subject or the body.")),
        ), closing=(
            _("In the marketplace, AI screens the text of every review and reply before it appears. If yours is hidden, "
              "you can ask a person to look at the decision again. AI can be wrong, so check important results."),
        )),
        Section("sharing", _("Who we share it with"), text=(
            _("We share only what each of these needs to do its part:"),
        ), items=(
            (_("Hosting and email"), _("Cloudflare and the providers that store our database and deliver our email.")),
            (_("Payments"), _("Moyasar, for customer payments and payments to consultants.")),
            (_("Artificial intelligence"), _("DeepSeek, as described above.")),
            (_("Page files"), _("jsDelivr, which delivers some style and script files and sees your IP address.")),
            (_("Services you connect"), _("Microsoft, Google, Cloudflare or Telegram, only when your company connects "
                                          "them.")),
            (_("Breach alerts"), _("your verified domain name, sent to a breach-notification service when this feature "
                                   "is on.")),
            (_("Consultants"), _("the details and messages in a ticket you open with them.")),
            (_("Authorities"), _("when the law requires it.")),
        ), closing=(
            _("Some of these providers process data outside Saudi Arabia."),
        )),
        Section("retention", _("How long we keep it"), text=(
            _("We keep personal data while your account or workspace is open, and after that only as long as we need it "
              "for the reasons above or the law requires it."),
        ), items=(
            ("", _("Disconnecting a service deletes the access keys we hold for it.")),
            ("", _("Deleting a workspace permanently deletes its domains, findings, reports, reviews and connections.")),
            ("", _("We keep payment and payout records for as long as accounting and tax rules require.")),
            ("", _("Ratings you gave a consultant stay on the consultant's profile.")),
            ("", _("Deleted data can stay in backups until those backups are replaced.")),
        )),
        Section("security", _("How we protect it"), text=(
            _("Connections to HISN are encrypted. Access keys and bank account numbers are also encrypted in our "
              "database, access depends on each person's role, and HISN staff must use two-step sign-in."),
            _("No system is perfectly secure. If a breach puts your data at risk, we inform you and the authorities as "
              "the law requires."),
        )),
        Section("rights", _("Your rights"), text=(_("You can ask us to:"),), items=(
            ("", _("tell you what data we hold about you and why;")),
            ("", _("give you a copy of it;")),
            ("", _("correct or complete it;")),
            ("", _("delete it when we no longer need it;")),
            ("", _("stop using it when our use depends on your consent.")),
        ), closing=(
            _("We may need to confirm who you are first. You can also complain to the Saudi Data and AI Authority "
              "(SDAIA)."),
        ), show_contact=True),
        Section("cookies", _("Cookies"), text=(
            _("HISN uses only necessary cookies: one keeps you signed in, one protects forms and one remembers your "
              "language. Your browser also remembers your theme and motion choices. We use no advertising or tracking "
              "cookies."),
        )),
        Section("children", _("Children"), text=(
            _("HISN is made for businesses and is not meant for anyone under 18."),
        )),
        Section("changes", _("Changes and contact"), text=(
            _("We may update this policy. The date at the top shows when it last changed, and we tell you about "
              "important changes before they apply."),
        ), show_contact=True),
    ),
)
