"""All text shown to the user, in English and Bangla.

Each entry is key: (English, Bangla). Numbers stay in 0-9 in both languages so
they match PaperCut and Excel. PaperCut's own button names stay in English
because PaperCut shows them in English.
"""

LANGUAGES = {"en": "English", "bn": "বাংলা"}
_language = "en"

MONTHS = {
    "en": ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"),
    "bn": ("জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর",
           "নভেম্বর", "ডিসেম্বর"),
}

TEXT = {
    "app.title": ("PaperCut Quota Updater", "পেপারকাট কোটা আপডেটার"),
    "app.subtitle": ("Set every monthly print balance with one upload",
                     "এক আপলোডেই সবার মাসিক প্রিন্ট ব্যালেন্স সেট করুন"),
    "lang.tip": ("Show the program in {name}.", "প্রোগ্রামটি {name} ভাষায় দেখান।"),

    "step.1": ("Choose files", "ফাইল বাছুন"),
    "step.2": ("Review", "যাচাই করুন"),
    "step.3": ("Create file", "ফাইল তৈরি"),
    "step.4": ("Upload", "আপলোড"),
    "step.1.tip": ("Choose the quota Excel file and the month.",
                   "কোটার এক্সেল ফাইল ও মাস বাছুন।"),
    "step.2.tip": ("Check the rows and fix the ones that are left out.",
                   "সারিগুলো যাচাই করুন এবং বাদ পড়াগুলো ঠিক করুন।"),
    "step.3.tip": ("Create the file that PaperCut can import.",
                   "পেপারকাটে ইমপোর্ট করার ফাইলটি তৈরি করুন।"),
    "step.4.tip": ("Import the file in PaperCut, then confirm it here.",
                   "ফাইলটি পেপারকাটে ইমপোর্ট করে এখানে নিশ্চিত করুন।"),

    "file.excel": ("Quota Excel file", "কোটার এক্সেল ফাইল"),
    "file.excel.tip": ("The workbook the IT team keeps. The program uses the sheet that has the columns "
                       "Username, Full Name and Total Balance. The file is never changed.",
                       "আইটি টিমের রাখা এক্সেল ফাইল। যে শিটে Username, Full Name ও Total Balance কলাম আছে, "
                       "প্রোগ্রাম সেটি ব্যবহার করে। ফাইলটি কখনও বদলানো হয় না।"),
    "file.browse": ("Browse...", "ব্রাউজ..."),
    "file.browse.tip": ("Find the file on this computer or the network.",
                        "এই কম্পিউটার বা নেটওয়ার্ক থেকে ফাইলটি খুঁজুন।"),
    "file.kind.excel": ("Excel workbook", "এক্সেল ফাইল"),
    "month": ("Quota month", "কোটার মাস"),
    "month.choose": ("Choose month", "মাস বাছুন"),
    "month.tip": ("The month these quotas are for. The program uses it to tell who is new this month.",
                  "কোটা যে মাসের জন্য। এই মাসে কে নতুন, তা প্রোগ্রাম এটি দিয়ে বোঝে।"),
    "check": ("Check file", "ফাইল যাচাই করুন"),
    "check.tip": ("Read the Excel file and check every row. Nothing is sent to PaperCut.",
                  "এক্সেল ফাইলটি পড়ে প্রতিটি সারি যাচাই করে। পেপারকাটে কিছু পাঠানো হয় না।"),

    "pending.ask": ("Did you upload this file to PaperCut?", "এই ফাইলটি কি পেপারকাটে আপলোড করেছেন?"),
    "pending.info": ("{file}\n{month}, {users}, created {date}", "{file}\n{month}, {users}, তৈরি {date}"),
    "pending.yes": ("I uploaded it", "আপলোড করেছি"),
    "pending.yes.tip": ("Click after PaperCut has imported the file. It is then saved in the History, and these users "
                        "count as having this month's quota.",
                        "পেপারকাটে ফাইলটি ইমপোর্ট হওয়ার পর ক্লিক করুন। তখন এটি ইতিহাসে সেভ হবে এবং এই ব্যবহারকারীরা এ "
                        "মাসের কোটা পেয়েছেন বলে গণ্য হবেন।"),
    "pending.no.tip": ("Click if the file was not imported. It is not saved in the History, and its users still count "
                       "as new.",
                       "ফাইলটি ইমপোর্ট না করলে ক্লিক করুন। এটি ইতিহাসে সেভ হবে না এবং এর ব্যবহারকারীরা তখনও নতুন হিসেবে "
                       "গণ্য হবেন।"),
    "pending.no": ("I did not use it", "ব্যবহার করিনি"),

    "view": ("Show", "দেখান"),
    "view.tip": ("Choose which rows the table shows. This does not change the file.",
                 "টেবিলে কোন সারিগুলো দেখাবে তা বাছুন। এতে ফাইল বদলায় না।"),
    "view.all": ("All rows", "সব সারি"),
    "view.all.tip": ("Every user row in the Excel sheet. Click to show them all.",
                     "এক্সেল শিটের সব ব্যবহারকারীর সারি। সব দেখতে ক্লিক করুন।"),
    "view.saved": ("Saved usernames", "সেভ করা ইউজারনেম"),
    "view.saved.tip": ("Rows with no username in the Excel file. The program filled in the username saved for that "
                       "name. Click to check them.",
                       "এক্সেল ফাইলে যেসব সারিতে ইউজারনেম নেই। ওই নামের জন্য সেভ করা ইউজারনেম প্রোগ্রাম বসিয়ে দিয়েছে। "
                       "যাচাই করতে ক্লিক করুন।"),
    "view.attention": ("Needs attention", "নজর দিন"),
    "view.attention.tip": ("Rows with a note, such as a very high balance, plus all rows left out. Click to show them.",
                           "যেসব সারিতে নোট আছে (যেমন খুব বেশি ব্যালেন্স) এবং বাদ পড়া সব সারি। দেখতে ক্লিক করুন।"),
    "view.out": ("Left out", "বাদ পড়েছে"),
    "view.out.tip": ("Rows that will not be in the file until you fix them. Click to show them.",
                     "ঠিক না করা পর্যন্ত এই সারিগুলো ফাইলে থাকবে না। দেখতে ক্লিক করুন।"),
    "total": ("Total balance", "মোট ব্যালেন্স"),
    "total.tip": ("The sum of all balances that will be in a file for everyone.",
                  "সবার জন্য তৈরি ফাইলে যত ব্যালেন্স থাকবে, তার যোগফল।"),

    "table.empty": ("Choose the quota Excel file and the month,\nthen click Check file.",
                    "কোটার এক্সেল ফাইল ও মাস বাছুন,\nতারপর \"ফাইল যাচাই করুন\" চাপুন।"),
    "table.none": ("No rows to show here.", "এখানে দেখানোর মতো কোনো সারি নেই।"),
    "summary.none": ("Users", "ব্যবহারকারী"),
    "summary": ("{users} ready, {rows} left out", "{users} প্রস্তুত, {rows} বাদ"),
    "col.status": ("Status", "অবস্থা"),
    "col.status.tip": ("Whether the row is ready for the file.",
                       "সারিটি ফাইলের জন্য প্রস্তুত কি না।"),
    "col.row": ("Row", "সারি"),
    "col.row.tip": ("Row number in the Excel sheet.", "এক্সেল শিটের সারি নম্বর।"),
    "col.department": ("Department", "বিভাগ"),
    "col.department.tip": ("Department from the Excel sheet. For information only.",
                           "এক্সেল শিটের বিভাগ। শুধু তথ্যের জন্য।"),
    "col.name": ("Full name", "পুরো নাম"),
    "col.name.tip": ("Full name from the Excel sheet.", "এক্সেল শিটের পুরো নাম।"),
    "col.user": ("PaperCut username", "পেপারকাট ইউজারনেম"),
    "col.user.tip": ("The PaperCut account that will get the balance.", "যে পেপারকাট অ্যাকাউন্টে ব্যালেন্স যাবে।"),
    "col.new": ("New balance", "নতুন ব্যালেন্স"),
    "col.new.tip": ("Total Balance from the Excel sheet. It replaces the balance in PaperCut.",
                    "এক্সেল শিটের Total Balance। এটি পেপারকাটের ব্যালেন্সের জায়গায় বসবে।"),
    "col.notes": ("Notes", "নোট"),
    "col.notes.tip": ("What to check on this row. Point at a note to read all of it.",
                      "এই সারিতে কী যাচাই করতে হবে। পুরোটা পড়তে নোটের ওপর মাউস রাখুন।"),
    "info": ("Sheet: {sheet}.", "শিট: {sheet}।"),
    "info.list": ("Checked with the PaperCut list of {date}.", "{date} তারিখের পেপারকাট তালিকার সঙ্গে মেলানো হয়েছে।"),
    "info.old": ("The list is old: save a new one as user_list.pdf.",
                 "তালিকাটি পুরোনো: নতুনটি user_list.pdf নামে সেভ করুন।"),
    "info.no_list": ("Not checked with PaperCut: user_list.pdf is not beside the program.",
                     "পেপারকাটের সঙ্গে মেলানো হয়নি: প্রোগ্রামের পাশে user_list.pdf নেই।"),


    "status.Ready": ("Ready", "প্রস্তুত"),
    "status.Saved username": ("Saved username", "সেভ করা নাম"),
    "status.Needs a username": ("Needs a username", "ইউজারনেম দরকার"),
    "status.Problem": ("Problem", "সমস্যা"),

    "enter": ("Enter username...", "ইউজারনেম লিখুন..."),
    "enter.tip": ("Type the PaperCut username for the selected row. It is saved for later months. Only for rows with "
                  "no username in the Excel file.",
                  "নির্বাচিত সারির পেপারকাট ইউজারনেম লিখুন। পরের মাসগুলোর জন্য তা সেভ থাকবে। শুধু যেসব সারিতে এক্সেল "
                  "ফাইলে ইউজারনেম নেই সেগুলোর জন্য।"),
    "folder": ("Open output folder", "আউটপুট ফোল্ডার খুলুন"),
    "folder.tip": ("Open the folder that holds the upload files and reports.",
                   "যে ফোল্ডারে আপলোড ফাইল ও রিপোর্ট থাকে সেটি খুলুন।"),
    "create": ("Create PaperCut file", "পেপারকাট ফাইল তৈরি করুন"),
    "create.tip": ("Create the upload file and a report. You confirm who is included first.",
                   "আপলোড ফাইল ও একটি রিপোর্ট তৈরি করুন। কারা থাকবে তা আগে আপনি নিশ্চিত করবেন।"),

    "ok": ("OK", "ঠিক আছে"),
    "ok.tip": ("Close this message.", "এই বার্তা বন্ধ করুন।"),
    "cancel": ("Cancel", "বাতিল"),
    "cancel.tip": ("Close without changing anything.", "কিছু না বদলে বন্ধ করুন।"),
    "close": ("Close", "বন্ধ করুন"),
    "close.tip": ("Close this window. The file stays in the output folder.",
                  "এই উইন্ডো বন্ধ করুন। ফাইলটি আউটপুট ফোল্ডারে থাকবে।"),

    "scope.title": ("Create PaperCut file", "পেপারকাট ফাইল তৈরি"),
    "scope.first": ("First upload for {month}", "{month}: প্রথম আপলোড"),
    "scope.again": ("{month} quotas were already uploaded on {date}", "{month}-এর কোটা {date} তারিখে আপলোড হয়েছে"),
    "scope.left": ("{rows} will be left out. Set Show to \"Left out\" to see why.",
                   "{rows} বাদ থাকবে। কারণ দেখতে \"দেখান\" থেকে \"বাদ পড়েছে\" বাছুন।"),
    "scope.all": ("Everyone ({n})", "সবাই ({n})"),
    "scope.first.text": ("Each balance is replaced with the full quota and each user becomes Restricted. "
                         "Any balance they have left is not added.",
                         "প্রত্যেকের ব্যালেন্সের জায়গায় পুরো কোটা বসবে এবং প্রত্যেকে Restricted হবেন। আগের অবশিষ্ট "
                         "ব্যালেন্স যোগ হবে না।"),
    "scope.all.tip": ("Create a file with every user who is ready.", "প্রস্তুত থাকা সব ব্যবহারকারীকে নিয়ে ফাইল তৈরি করুন।"),
    "scope.all.text": ("Refill everyone: users who already have this month's quota get it again.",
                       "সবাইকে আবার দিন: যাঁরা এ মাসের কোটা পেয়ে গেছেন তাঁরাও আবার পাবেন।"),
    "scope.safe": ("No change for {users}: the quota is the same as in the last upload.",
                   "{users}: কোটা আগের মতোই আছে, ব্যালেন্স বদলাবে না।"),
    "scope.nothing": ("Everything is up to date. No one is new and no quota has changed.",
                      "সব হালনাগাদ আছে। নতুন কেউ নেই এবং কারও কোটা বদলায়নি।"),
    "scope.new": ("New: {names}", "নতুন: {names}"),
    "scope.changed": ("Quota changed (reductions are yellow). The balance of each ticked user is set to exactly the quota in the "
                      "Excel file, however much they have already printed. Without a tick, the balance stays as it is.",
                      "কোটা বদলেছে (কমলে হলুদ)। টিক দিলে ব্যালেন্স হবে ঠিক এক্সেলের কোটার সমান।\n"
                      "আগে যা প্রিন্ট করেছেন তা হিসাবে আসবে না। টিক না থাকলে ব্যালেন্স বদলাবে না।"),
    "scope.update": ("Create for {n}", "{n} জনের জন্য তৈরি করুন"),
    "scope.update.text": ("Recommended: only new users and the ticked changes. Nobody else is touched.",
                          "প্রস্তাবিত: শুধু নতুন ও টিক দেওয়া ব্যবহারকারী। অন্যদের কিছু বদলাবে না।"),
    "scope.update.tip": ("Create a file with the new users and the ticked quota changes only.",
                         "শুধু নতুন ব্যবহারকারী ও টিক দেওয়া কোটার পরিবর্তন নিয়ে ফাইল তৈরি করুন।"),
    "tile.have": ("Already uploaded", "আগেই আপলোড হয়েছে"),
    "tile.have.tip": ("Users in this Excel file who already got this month's quota.",
                      "এই এক্সেল ফাইলের যাঁরা এ মাসের কোটা আগেই পেয়েছেন।"),
    "tile.new": ("New users", "নতুন ব্যবহারকারী"),
    "tile.new.tip": ("Users who are not in any upload for this month yet.", "এ মাসের কোনো আপলোডে যাঁরা এখনও নেই।"),
    "tile.up": ("Quota increased", "কোটা বেড়েছে"),
    "tile.up.tip": ("The Excel quota is higher than in the last upload.", "এক্সেলের কোটা আগের আপলোডের চেয়ে বেশি।"),
    "tile.down": ("Quota reduced", "কোটা কমেছে"),
    "tile.down.tip": ("The Excel quota is lower than in the last upload. The balance of ticked users goes down to it.",
                      "এক্সেলের কোটা আগের আপলোডের চেয়ে কম। টিক দেওয়া ব্যবহারকারীদের ব্যালেন্স কমে তার সমান হবে।"),
    "boost.tick.tip": ("Click the tick to include or skip this user.", "এই ব্যবহারকারীকে রাখতে বা বাদ দিতে টিকে ক্লিক করুন।"),
    "boost.was": ("Old quota", "আগের কোটা"),
    "boost.was.tip": ("The quota in the last upload.", "আগের আপলোডের কোটা।"),
    "boost.extra": ("Change", "পরিবর্তন"),
    "boost.extra.tip": ("The quota in the Excel file minus the old quota.", "এক্সেল ফাইলের কোটা থেকে আগের কোটা বাদ দিয়ে।"),
    "boost.set": ("Balance to set", "যা সেট হবে"),
    "boost.set.tip": ("The quota in the Excel file. PaperCut will show exactly this balance after the import.",
                      "এক্সেল ফাইলের কোটা। ইমপোর্টের পর পেপারকাটে ঠিক এই ব্যালেন্স দেখাবে।"),
    "warn.title": ("Check these users", "এই ব্যবহারকারীদের যাচাই করুন"),
    "warn.head": ("{rows} to check before you continue", "এগোনোর আগে {rows} যাচাই করুন"),
    "warn.out": ("{rows} will be left out of the file until fixed.", "ঠিক না করা পর্যন্ত {rows} ফাইলে থাকবে না।"),
    "warn.doubt": ("{rows} will be in the file, but look different from the PaperCut list.",
                   "{rows} ফাইলে থাকবে, কিন্তু পেপারকাট তালিকার সঙ্গে মিলছে না।"),
    "warn.date": ("The list is from {date} and may be out of date. If a user is new or the username is right, click "
                  "\"All are correct\".",
                  "তালিকাটি {date} তারিখের, তাই পুরোনো হতে পারে।\n"
                  "ব্যবহারকারী নতুন হলে বা ইউজারনেম ঠিক থাকলে \"সব ঠিক আছে\" চাপুন।"),
    "warn.excel": ("Name in Excel", "এক্সেলে নাম"),
    "warn.papercut": ("Name in the list", "তালিকায় নাম"),
    "warn.what": ("What to check", "কী দেখতে হবে"),
    "warn.confirm.tip": ("You checked these users and the usernames are right. The program will not ask again.",
                         "আপনি যাচাই করেছেন এবং ইউজারনেমগুলো ঠিক আছে। প্রোগ্রাম আর জিজ্ঞেস করবে না।"),
    "warn.show": ("Show these rows", "সারিগুলো দেখান"),
    "warn.show.tip": ("Go to the table with only the rows that need attention.", "শুধু নজর দেওয়ার সারিগুলো টেবিলে দেখান।"),
    "warn.confirm": ("All are correct", "সব ঠিক আছে"),
    "warn.later": ("Close", "বন্ধ করুন"),
    "warn.later.tip": ("Close for now. The warning comes back at the next check.",
                       "আপাতত বন্ধ করুন। পরের যাচাইয়ে সতর্কতাটি আবার আসবে।"),
    "history": ("History", "ইতিহাস"),
    "history.tip": ("See every file uploaded to PaperCut, open old reports, and look up what a user was given.",
                    "পেপারকাটে আপলোড হওয়া সব ফাইল দেখুন, পুরোনো রিপোর্ট খুলুন এবং কে কত কোটা পেয়েছেন তা খুঁজুন।"),
    "history.none": ("Nothing here yet. A file is added when you click \"I uploaded it\".",
                     "এখনও কিছু নেই। \"আপলোড করেছি\" চাপলে ফাইল এখানে যোগ হয়।"),
    "history.sum": ("Uploaded files: {n}. Total balance: {total}.", "আপলোড হওয়া ফাইল: {n}। মোট ব্যালেন্স: {total}।"),
    "history.uploaded": ("Uploaded", "আপলোড"),
    "history.uploaded.tip": ("When \"I uploaded it\" was clicked.", "কখন \"আপলোড করেছি\" চাপা হয়েছে।"),
    "history.head": ("History of files and quotas", "ফাইল ও কোটার ইতিহাস"),
    "history.search": ("Find a user", "ব্যবহারকারী খুঁজুন"),
    "history.search.tip": ("Type part of a name or username to see every quota that user was given. Leave it empty to "
                           "see the files.",
                           "কাকে কবে কত কোটা দেওয়া হয়েছে দেখতে নাম বা ইউজারনেমের অংশ লিখুন। ফাইলগুলো দেখতে খালি রাখুন।"),
    "history.all": ("All months", "সব মাস"),
    "history.month.tip": ("The month the quotas are for.", "কোটা যে মাসের জন্য।"),
    "history.found": ("{n} records for {users}", "{users}, মোট {n}টি রেকর্ড"),
    "history.missing": ("{file} is no longer in the output folder.", "{file} আর আউটপুট ফোল্ডারে নেই।"),
    "history.month": ("Month", "মাস"),
    "history.kind": ("Who is in it", "কারা আছেন"),
    "history.kind.tip": ("Everyone, or only new users and changed quotas.", "সবাই, নাকি শুধু নতুন ব্যবহারকারী ও বদলানো কোটা।"),
    "history.count": ("Users", "জন"),
    "history.count.tip": ("Number of users in the file.", "ফাইলে কতজন আছেন।"),
    "history.total": ("Total", "মোট"),
    "history.total.tip": ("Sum of all balances in the file.", "ফাইলের সব ব্যালেন্সের যোগফল।"),
    "history.reduced": ("Reduced", "কমেছে"),
    "history.reduced.tip": ("Number of users whose quota and balance were lowered.", "কতজনের কোটা ও ব্যালেন্স কমানো হয়েছে।"),
    "history.change": ("Change", "পরিবর্তন"),
    "history.change.tip": ("How much the quota went up or down during the month.", "মাসের মাঝে কোটা কতটা বেড়েছে বা কমেছে।"),
    "history.by": ("Made by", "তৈরি করেছেন"),
    "history.by.tip": ("The Windows user who made the file.", "যে Windows ব্যবহারকারী ফাইলটি তৈরি করেছেন।"),
    "history.user": ("Username", "ইউজারনেম"),
    "history.user.tip": ("The PaperCut account.", "পেপারকাট অ্যাকাউন্ট।"),
    "history.name": ("Full name", "পুরো নাম"),
    "history.name.tip": ("Full name from the Excel file at that time.", "তখনকার এক্সেল ফাইলের পুরো নাম।"),
    "history.quota": ("Quota", "কোটা"),
    "history.quota.tip": ("The full monthly quota at that time.", "তখনকার পুরো মাসিক কোটা।"),
    "history.given": ("In the file", "ফাইলে ছিল"),
    "history.given.tip": ("The balance in the upload file.", "আপলোড ফাইলের ব্যালেন্স।"),
    "history.file": ("File", "ফাইল"),
    "history.files": ("Files", "ফাইল"),
    "history.users": ("Users", "ব্যবহারকারী"),
    "history.report": ("Open report", "রিপোর্ট খুলুন"),
    "history.report.tip": ("Open the Excel report of the selected file.", "নির্বাচিত ফাইলের এক্সেল রিপোর্ট খুলুন।"),
    "history.txt": ("Open upload file", "আপলোড ফাইল খুলুন"),
    "history.txt.tip": ("Open the text file that was made for PaperCut.", "পেপারকাটের জন্য তৈরি টেক্সট ফাইলটি খুলুন।"),
    "history.export": ("Export to Excel", "এক্সেলে নিন"),
    "history.export.tip": ("Save the whole history as an Excel file in the output folder and open it.",
                           "পুরো ইতিহাস এক্সেল ফাইল হিসেবে আউটপুট ফোল্ডারে সেভ করে খুলুন।"),
    "history.close.tip": ("Close the history.", "ইতিহাস বন্ধ করুন।"),
    "kind.everyone": ("Everyone", "সবাই"),
    "kind.new": ("New users", "নতুন ব্যবহারকারী"),
    "kind.increased": ("Increases", "বাড়তি কোটা"),
    "kind.new-and-increased": ("New and increases", "নতুন ও বাড়তি কোটা"),
    "kind.reduced": ("Reductions", "কমানো কোটা"),
    "kind.mixed": ("Several changes", "একাধিক পরিবর্তন"),

    "charts": ("Charts", "চার্ট"),
    "charts.tip": ("See quotas by department, the highest quotas and the uploads of each month.",
                   "বিভাগ অনুযায়ী কোটা, সবচেয়ে বেশি কোটা এবং প্রতি মাসের আপলোড চার্টে দেখুন।"),
    "charts.head": ("Quota charts", "কোটার চার্ট"),
    "charts.show": ("Show", "দেখান"),
    "charts.show.tip": ("Choose the checked Excel file or a month that was uploaded.",
                        "যাচাই করা এক্সেল ফাইল অথবা আপলোড হওয়া কোনো মাস বাছুন।"),
    "charts.current": ("Excel file (checked now)", "এক্সেল ফাইল (এখন যাচাই করা)"),
    "charts.month": ("{month} (uploaded)", "{month} (আপলোড হয়েছে)"),
    "charts.users": ("Users", "ব্যবহারকারী"),
    "charts.users.tip": ("Number of users with a quota.", "যতজনের কোটা আছে।"),
    "charts.total": ("Total balance", "মোট ব্যালেন্স"),
    "charts.total.tip": ("Sum of all quotas.", "সব কোটার যোগফল।"),
    "charts.average": ("Average quota", "গড় কোটা"),
    "charts.average.tip": ("Total balance divided by the number of users.", "মোট ব্যালেন্সকে ব্যবহারকারীর সংখ্যা দিয়ে ভাগ।"),
    "charts.top": ("Highest quota", "সর্বোচ্চ কোটা"),
    "charts.top.tip": ("The largest quota of a single user.", "একজন ব্যবহারকারীর সবচেয়ে বড় কোটা।"),
    "charts.empty": ("Check an Excel file first.", "আগে একটি এক্সেল ফাইল যাচাই করুন।"),
    "charts.close.tip": ("Close the charts.", "চার্ট বন্ধ করুন।"),
    "chart.department": ("Quota by department", "বিভাগ অনুযায়ী কোটা"),
    "chart.department.tip": ("{name}\n{total} ({share} of the total)\n{users}", "{name}\n{total} (মোটের {share})\n{users}"),
    "chart.no_department": ("No department", "বিভাগ নেই"),
    "chart.other": ("Other departments", "অন্যান্য বিভাগ"),
    "chart.highest": ("Highest quotas", "সবচেয়ে বেশি কোটা"),
    "chart.highest.note": ("These {n} users have {share} of the total balance", "মোট ব্যালেন্সের {share} এই {n} জনের"),
    "chart.highest.tip": ("{name}, {department}\n{total} ({share} of the total)", "{name}, {department}\n{total} (মোটের {share})"),
    "chart.sizes": ("Users by size of quota", "কোটার পরিমাণ অনুযায়ী ব্যবহারকারী"),
    "chart.sizes.tip": ("{users} with a quota of {label}", "{label} কোটা: {users}"),
    "chart.months": ("Uploaded balance by month", "মাস অনুযায়ী আপলোড করা ব্যালেন্স"),
    "chart.months.tip": ("{month}: {total}\nFirst upload: {first}\nNew users: {added}\nExtra: {extra}",
                         "{month}: {total}\nপ্রথম আপলোড: {first}\nনতুন ব্যবহারকারী: {added}\nবাড়তি: {extra}"),
    "chart.months.empty": ("Months appear here after you click \"I uploaded it\".",
                           "\"আপলোড করেছি\" চাপার পর মাসগুলো এখানে দেখাবে।"),
    "chart.first": ("First upload", "প্রথম আপলোড"),
    "chart.added": ("New users", "নতুন ব্যবহারকারী"),
    "chart.extra": ("Extra", "বাড়তি"),

    "reduce.head": ("Lower the balance of {users}?", "{users}: ব্যালেন্স কমাবেন?"),
    "reduce.text": ("When you import the file, PaperCut sets each balance to exactly \"Balance to set\", the quota in the Excel "
                    "file. What they have printed so far is not counted. An import cannot be undone, but you can change a "
                    "quota again later. Nothing changes in PaperCut until you import the file.",
                    "ইমপোর্ট করলে প্রত্যেকের ব্যালেন্স হবে ঠিক \"যা সেট হবে\" কলামের সমান।\n"
                    "এটি এক্সেল ফাইলের কোটা। আগে যা প্রিন্ট করেছেন তা হিসাবে আসবে না।\n"
                    "ইমপোর্ট ফিরিয়ে নেওয়া যায় না, তবে পরে কোটা আবার বদলানো যায়।\n"
                    "ইমপোর্ট না করা পর্যন্ত পেপারকাটে কিছু বদলাবে না।"),
    "reduce.empty": ("These users will have 0 and cannot print: {names}", "এঁদের ব্যালেন্স 0 হবে, প্রিন্ট করতে পারবেন না: {names}"),
    "reduce.saved": ("The change is written in the Excel report. It is added to the History when you click \"I uploaded it\".",
                     "পরিবর্তনটি এক্সেল রিপোর্টে লেখা থাকবে।\n\"আপলোড করেছি\" চাপলে এটি ইতিহাসে যোগ হবে।"),
    "reduce.yes": ("Yes, lower them", "হ্যাঁ, কমান"),
    "reduce.yes.tip": ("Create the file with these lower balances.", "এই কমানো ব্যালেন্সসহ ফাইল তৈরি করুন।"),
    "reduce.no": ("Go back", "ফিরে যান"),
    "reduce.no.tip": ("Go back without creating a file.", "ফাইল তৈরি না করে ফিরে যান।"),
    "refill.head": ("Give everyone the full quota again?", "সবাইকে আবার পুরো কোটা দেবেন?"),
    "refill.text": ("{users} already received this month's quota. This file sets them back to the full amount, so "
                    "whatever they have spent is given to them again.",
                    "{users} এ মাসের কোটা আগেই পেয়েছেন। এই ফাইল তাঁদের ব্যালেন্স আবার পুরো কোটায় ফিরিয়ে দেবে, অর্থাৎ যা "
                    "খরচ করেছেন তা আবার পাবেন।"),
    "refill.yes": ("Yes, refill everyone", "হ্যাঁ, সবাইকে আবার দিন"),
    "refill.yes.tip": ("Create a file with the full quota for every user.",
                       "সব ব্যবহারকারীর জন্য পুরো কোটা দিয়ে ফাইল তৈরি করুন।"),
    "more": ("{names} and {n} more", "{names} এবং আরও {n} জন"),

    "name.title": ("Enter username", "ইউজারনেম লিখুন"),
    "name.row": ("Excel row {n}: {name}", "এক্সেল সারি {n}: {name}"),
    "name.balance": ("New balance: {balance}", "নতুন ব্যালেন্স: {balance}"),
    "name.ask": ("What is this person's username in PaperCut?", "পেপারকাটে এই ব্যক্তির ইউজারনেম কী?"),
    "name.entry.tip": ("Type it exactly as it appears on PaperCut's Users page.",
                       "পেপারকাটের Users পাতায় যেমন আছে ঠিক তেমন লিখুন।"),
    "name.taken": ("Row {n} already uses this username.", "{n} নম্বর সারিতে এই ইউজারনেম আগে থেকেই আছে।"),
    "name.hint": ("Copy it from PaperCut's Users page.", "পেপারকাটের Users পাতা থেকে কপি করুন।"),
    "name.is": ("In the PaperCut list this is: {name}", "পেপারকাট তালিকায় ইনি: {name}"),
    "name.unknown": ("Not in the PaperCut list of {date}. Fine for a new user; otherwise check the spelling.",
                     "{date} তারিখের তালিকায় নেই। নতুন হলে ঠিক আছে, নইলে বানান দেখুন।"),
    "name.in_use": ("   ✓ in use", "   ✓ ব্যবহৃত হচ্ছে"),
    "name.found": ("Suggestions from PaperCut:", "পেপারকাট থেকে পরামর্শ:"),
    "name.found.tip": ("Click to use this account. Its balance in the list is {balance}.",
                       "এই অ্যাকাউন্টটি নিতে ক্লিক করুন। তালিকায় এর ব্যালেন্স {balance}।"),
    "name.save": ("Save username", "ইউজারনেম সেভ করুন"),
    "name.save.tip": ("Use this username now and in later months.", "এখন এবং পরের মাসগুলোতে এই ইউজারনেম ব্যবহার করুন।"),

    "done.title": ("File created", "ফাইল তৈরি হয়েছে"),
    "done.head": ("The file for {users} is ready", "{users}র ফাইল প্রস্তুত"),
    "done.text": ("{file}\n\nIn PaperCut:\n1.  Back up first.\n2.  Go to Users > Batch import and choose this file.\n"
                  "3.  Untick \"Create new users if they do not already exist\".\n"
                  "4.  Click Import. If PaperCut updates fewer than {n} users, a username is wrong.\n"
                  "5.  Come back here and click \"I uploaded it\".",
                  "{file}\n\nপেপারকাটে:\n1.  আগে ব্যাকআপ নিন।\n2.  Users > Batch import-এ গিয়ে এই ফাইলটি বাছুন।\n"
                  "3.  \"Create new users if they do not already exist\" থেকে টিক তুলে দিন।\n"
                  "4.  Import চাপুন। পেপারকাট {n} জনের কম আপডেট করলে কোনো ইউজারনেম ভুল আছে।\n"
                  "5.  এখানে ফিরে \"আপলোড করেছি\" চাপুন।"),

    "busy": ("Reading the file...", "ফাইল পড়া হচ্ছে..."),
    "toast.checked": ("File checked: {users} ready", "ফাইল যাচাই হয়েছে: {users} প্রস্তুত"),
    "toast.saved": ("Saved: {user}", "সেভ হয়েছে: {user}"),
    "toast.uploaded": ("Upload recorded for {month}", "{month}-এর আপলোড নথিভুক্ত হয়েছে"),
    "toast.unused": ("The file was marked as not used", "ফাইলটি অব্যবহৃত হিসেবে চিহ্নিত হয়েছে"),

    "msg.title": ("Please check", "অনুগ্রহ করে দেখুন"),
    "msg.error": ("Something is wrong", "একটি সমস্যা হয়েছে"),
    "msg.choose_excel": ("Choose the quota Excel file.", "কোটার এক্সেল ফাইলটি বাছুন।"),
    "msg.choose_month": ("Choose the quota month.", "কোটার মাস বাছুন।"),
    "msg.pending": ("First answer the question in the yellow bar: was the last file uploaded to PaperCut?",
                    "আগে হলুদ বারের প্রশ্নের উত্তর দিন: আগের ফাইলটি কি পেপারকাটে আপলোড করা হয়েছে?"),
    "msg.changed": ("The Excel file has changed. Click Check file again.",
                    "এক্সেল ফাইলটি বদলে গেছে। আবার \"ফাইল যাচাই করুন\" চাপুন।"),
    "msg.tampered": ("The upload file was changed or removed after this program created it. Compare its balances with "
                     "PaperCut.",
                     "প্রোগ্রাম তৈরি করার পর আপলোড ফাইলটি বদলানো বা সরানো হয়েছে। এর ব্যালেন্সগুলো পেপারকাটের সঙ্গে মিলিয়ে দেখুন।"),
    "msg.not_created": ("The file was not created.\n\n{detail}", "ফাইলটি তৈরি হয়নি।\n\n{detail}"),

    "err.pdf_open": ("Could not open user_list.pdf.\n\n{detail}", "user_list.pdf খোলা যায়নি।\n\n{detail}"),
    "err.pdf_layout": ("Page {page} of user_list.pdf does not look like PaperCut's User list report. Save the report "
                       "again without changing its columns.",
                       "user_list.pdf-এর {page} নম্বর পাতা পেপারকাটের User list রিপোর্টের মতো নয়। কলাম না বদলে রিপোর্টটি "
                       "আবার সেভ করুন।"),
    "err.pdf_incomplete": ("user_list.pdf is incomplete. Download the User list report from PaperCut again.",
                           "user_list.pdf অসম্পূর্ণ। পেপারকাট থেকে User list রিপোর্ট আবার ডাউনলোড করুন।"),
    "err.xls_locked": ("The Excel file is locked. Close it and try again.",
                       "এক্সেল ফাইলটি লক করা। বন্ধ করে আবার চেষ্টা করুন।"),
    "err.xls_open": ("Could not open the Excel file. It must be an .xlsx file.\n\n{detail}",
                     "এক্সেল ফাইল খোলা যায়নি। এটি .xlsx ফাইল হতে হবে।\n\n{detail}"),
    "err.xls_columns": ("No sheet has the columns 'Username', 'Full Name' and 'Total Balance'.",
                        "কোনো শিটে 'Username', 'Full Name' ও 'Total Balance' কলাম নেই।"),
    "err.xls_rows": ("The sheet has more than {limit} rows. Delete the rows that are not needed.",
                     "শিটে {limit}-এর বেশি সারি আছে। অপ্রয়োজনীয় সারি মুছে দিন।"),
    "err.xls_empty": ("Sheet '{sheet}' has no user rows.", "'{sheet}' শিটে কোনো ব্যবহারকারীর সারি নেই।"),
    "err.data_read": ("Could not read {path}.\n\n{detail}", "{path} পড়া যায়নি।\n\n{detail}"),
    "err.data_damaged": ("{path} is damaged.", "{path} ফাইলটি নষ্ট হয়ে গেছে।"),
    "err.no_users": ("There are no users to put in the file.", "ফাইলে দেওয়ার মতো কোনো ব্যবহারকারী নেই।"),
    "err.bad_username": ("PaperCut cannot import the username '{user}'.",
                         "'{user}' ইউজারনেমটি পেপারকাট ইমপোর্ট করতে পারবে না।"),

    "note.new": ("New this month, not uploaded yet.", "এ মাসে নতুন, এখনও আপলোড হয়নি।"),
    "note.increased": ("Quota increased from {old} to {new}.", "কোটা {old} থেকে বেড়ে {new} হয়েছে।"),
    "note.reduced": ("Quota reduced from {old} to {new}.", "কোটা {old} থেকে কমে {new} হয়েছে।"),
    "note.unknown": ("Not in the list: new or misspelled.", "তালিকায় নেই: নতুন বা বানান ভুল।"),
    "note.similar": ("Similar: {users}.", "কাছাকাছি: {users}।"),
    "note.name_differs": ("The list has this username as '{name}'.", "তালিকায় এই ইউজারনেমটি '{name}'-এর।"),
    "note.other_account": ("Unused in the list. This person has {users} in use.",
                           "তালিকায় এটি অব্যবহৃত। এই ব্যক্তির {users} চালু আছে।"),
    "note.no_username": ("Username is blank in the Excel file. Click Enter username.",
                         "এক্সেল ফাইলে ইউজারনেম খালি। \"ইউজারনেম লিখুন\" চাপুন।"),
    "note.bad_username": ("PaperCut cannot import this username.", "এই ইউজারনেম পেপারকাট ইমপোর্ট করতে পারবে না।"),
    "note.space": ("Username contains a space. Check that it is not a full name.",
                   "ইউজারনেমে ফাঁকা জায়গা আছে। এটি পুরো নাম কি না দেখুন।"),
    "note.duplicate": ("Rows {rows} all use '{user}'. Keep only one.",
                       "{rows} নম্বর সারিগুলো একই '{user}'-কে দেখায়। একটি রাখুন।"),
    "note.zero": ("Balance is 0, so this user will not be able to print.",
                  "ব্যালেন্স 0, তাই এই ব্যবহারকারী প্রিন্ট করতে পারবেন না।"),
    "note.high": ("Balance is above {limit}. Check the amount.", "ব্যালেন্স {limit}-এর বেশি। পরিমাণটি যাচাই করুন।"),
    "note.no_balance": ("Total Balance is empty. If it is a formula, open the file in Excel, save it and try again.",
                        "Total Balance খালি। এটি ফর্মুলা হলে ফাইলটি এক্সেলে খুলে সেভ করে আবার চেষ্টা করুন।"),
    "note.not_number": ("Total Balance is not a number: {raw}", "Total Balance কোনো সংখ্যা নয়: {raw}"),
    "note.too_large": ("Total Balance is impossibly large.", "Total Balance অসম্ভব রকম বড়।"),
    "note.negative": ("Total Balance is negative: {raw}", "Total Balance ঋণাত্মক: {raw}"),

    "report.rows": ("All rows", "সব সারি"),
    "report.change": ("Change made", "যা বদলানো হয়েছে"),
    "report.lowered": ("Lowered from {old}. Balance set to {new}.", "{old} থেকে কমানো হয়েছে। ব্যালেন্স সেট {new}।"),
    "report.raised": ("Raised from {old}. Balance set to {new}.", "{old} থেকে বাড়ানো হয়েছে। ব্যালেন্স সেট {new}।"),
    "report.in_file": ("Balance in upload file", "আপলোড ফাইলে ব্যালেন্স"),
}

COUNTS = {
    "user": (("{n:,} user", "{n:,} users"), ("{n:,} জন ব্যবহারকারী",) * 2),
    "row": (("{n:,} row", "{n:,} rows"), ("{n:,}টি সারি",) * 2),
}


def set_language(code):
    global _language
    _language = code if code in LANGUAGES else "en"


def language():
    return _language


def _pick(pair):
    return pair[_language == "bn"]


def t(key, **values):
    text = _pick(TEXT[key])
    return text.format(**values) if values else text


def count(number, noun):
    return _pick(COUNTS[noun])[number != 1].format(n=number)


def month_label(key):
    year, month = key.split("-")
    return f"{MONTHS[_language][int(month) - 1]} {year}"


def date_label(when, time=False):
    text = f"{when.day} {MONTHS[_language][when.month - 1]} {when.year}"
    return f"{text}, {when:%H:%M}" if time else text
