# ==============================================================================
# RAZORPAY PAYMENT, ANTI-ABUSE & AUTO-EXPIRY SYSTEM (/pay)
# ==============================================================================
from datetime import timedelta

RAZORPAY_PLANS = {
    "trial_20": {
        "name": "3 Days Trial",
        "amount": 20,
        "days": 3,
        "link": "https://rzp.io/rzp/YjQeWCv1",
    },
    "monthly_30": {
        "name": "1 Month Access",
        "amount": 30,
        "days": 30,
        "link": "https://rzp.io/rzp/Zr98AlFl",
    },
    "full_99": {
        "name": "Full Batch (Till Exam)",
        "amount": 99,
        "days": 365,
        "link": "https://rzp.io/rzp/LsWBks8",
    },
}


def get_pay_menu_keyboard(user_id):
    """Build inline keyboard with anti-abuse checks."""
    kb = InlineKeyboardMarkup(row_width=1)
    user_doc = admissions_col.find_one({"userId": str(user_id)}) if admissions_col is not None else None
    used_20 = bool(user_doc and user_doc.get("hasUsedTrial20"))
    used_30 = bool(user_doc and user_doc.get("hasUsedMonthly30"))

    if not used_20:
        kb.add(InlineKeyboardButton("⚡ 3 Days Trial — ₹20", callback_data="pay_select_trial_20"))
    if not used_30:
        kb.add(InlineKeyboardButton("🔥 1 Month Access — ₹30 (Popular)", callback_data="pay_select_monthly_30"))
    kb.add(InlineKeyboardButton("👑 Full Batch (Till Exam) — ₹99", callback_data="pay_select_full_99"))
    return kb


@bot.callback_query_handler(func=lambda call: call.data.startswith("askpay_"))
def handle_admin_ask_payment(call):
    if str(call.from_user.id) != str(ADMIN_ID):
        return bot.answer_callback_query(call.id, "Only Admin can do this!", show_alert=True)

    target_user_id = call.data.replace("askpay_", "")
    if admissions_col is not None:
        admissions_col.update_one(
            {"userId": str(target_user_id)},
            {"$set": {"status": "awaiting_payment"}},
            upsert=True
        )

    bot.edit_message_text(
        f"💳 *Payment Requested!* Student `{target_user_id}` ko Razorpay payment plans bhej diye gaye hain.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="Markdown"
    )
    pay_text = (
        "💳 *अंतिम प्रहार™ — Batch Admission Fee*\n\n"
        "Aapki admission details verify ho gayi hain! Group join karne ke liye apna plan chunein:\n"
        "• ⚡ *3 Days Trial:* ₹20 (Sirf ek baar)\n"
        "• 🔥 *1 Month Access:* ₹30\n"
        "• 👑 *Full Batch (Till Exam):* ₹99\n\n"
        "_Niche diye gaye button par tap karein:_ 👇"
    )
    try:
        bot.send_message(int(target_user_id), pay_text, parse_mode="Markdown", reply_markup=get_pay_menu_keyboard(target_user_id))
    except Exception as e:
        logging.error(f"Could not send payment prompt to {target_user_id}: {e}")

    bot.answer_callback_query(call.id, "Payment options sent to student!")


@bot.message_handler(commands=["pay"])
def handle_pay_command(message):
    user_id = str(message.from_user.id)
    text = (
        "💳 *अंतिम प्रहार™ — Batch Payment*\n\n"
        "Apna plan chunein:\n"
        "• ⚡ *3 Days Trial:* ₹20 (Sirf ek baar)\n"
        "• 🔥 *1 Month Access:* ₹30\n"
        "• 👑 *Full Batch (Till Exam):* ₹99\n\n"
        "_Niche diye gaye button par tap karein:_ 👇"
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=get_pay_menu_keyboard(user_id))


@bot.callback_query_handler(func=lambda call: call.data.startswith("pay_select_"))
def handle_pay_select(call):
    plan_key = call.data.replace("pay_select_", "")
    plan = RAZORPAY_PLANS.get(plan_key)
    if not plan:
        return bot.answer_callback_query(call.id, "Invalid plan!")

    user_id = str(call.from_user.id)
    if admissions_col is not None:
        user_doc = admissions_col.find_one({"userId": user_id})
        if user_doc:
            if plan_key == "trial_20" and user_doc.get("hasUsedTrial20"):
                return bot.answer_callback_query(call.id, "❌ Aap ₹20 trial pehle use kar chuke hain!", show_alert=True)
            if plan_key == "monthly_30" and user_doc.get("hasUsedMonthly30"):
                return bot.answer_callback_query(call.id, "❌ Aap ₹30 plan pehle use kar chuke hain! ₹99 wala chunein.", show_alert=True)

    text = (
        f"💳 *Payment Details*\n"
        f"━━━━━━━━━━━━━━━━━\n"
        f"📦 *Plan:* {plan['name']}\n"
        f"📅 *Duration:* {plan['days']} days\n"
        f"💰 *Amount:* ₹{plan['amount']}\n\n"
        f"1️⃣ Niche *Pay ₹{plan['amount']}* button par tap karke payment karein.\n"
        f"2️⃣ Payment hone ke baad *I Have Paid ✅* button dabayein."
    )
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton(f"🔗 Pay ₹{plan['amount']} (Razorpay)", url=plan["link"]))
    kb.add(InlineKeyboardButton("I Have Paid ✅", callback_data=f"pay_done_{plan_key}"))
    kb.add(InlineKeyboardButton("⬅️ Back to Plans", callback_data="pay_back"))

    bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=kb)
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data == "pay_back")
def handle_pay_back(call):
    user_id = str(call.from_user.id)
    text = (
        "💳 *अंतिम प्रहार™ — Batch Payment*\n\n"
        "Apna plan chunein:\n"
        "• ⚡ *3 Days Trial:* ₹20 (Sirf ek baar)\n"
        "• 🔥 *1 Month Access:* ₹30\n"
        "• 👑 *Full Batch (Till Exam):* ₹99\n\n"
        "_Niche diye gaye button par tap karein:_ 👇"
    )
    bot.edit_message_text(text, chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown", reply_markup=get_pay_menu_keyboard(user_id))
    bot.answer_callback_query(call.id)


@bot.callback_query_handler(func=lambda call: call.data.startswith("pay_done_"))
def handle_pay_done(call):
    plan_key = call.data.replace("pay_done_", "")
    plan = RAZORPAY_PLANS.get(plan_key)
    if not plan:
        return bot.answer_callback_query(call.id, "Invalid plan!")

    user_id = str(call.from_user.id)
    username = f"@{call.from_user.username}" if call.from_user.username else "N/A"
    full_name = call.from_user.first_name or "Student"

    bot.edit_message_text(
        f"⏳ *Verification Pending!*\n\nAapki *{plan['name']} (₹{plan['amount']})* ki request Admin ko bhej di gayi hai.\n"
        f"Verify hote hi aapko yahan turant group access mil jayega!",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="Markdown"
    )
    bot.answer_callback_query(call.id, "Request sent to Admin!")

    admin_text = (
        f"🔔 *New Razorpay Payment Claim!*\n\n"
        f"👤 *Student:* {full_name} ({username})\n"
        f"🆔 *User ID:* `{user_id}`\n"
        f"📦 *Plan:* {plan['name']} (₹{plan['amount']})\n\n"
        f"Razorpay Dashboard mein check karke Approve karein:"
    )
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("✅ Approve", callback_data=f"rzp_approve_{user_id}_{plan_key}"),
        InlineKeyboardButton("❌ Reject", callback_data=f"rzp_reject_{user_id}_{plan_key}")
    )
    try:
        bot.send_message(ADMIN_ID, admin_text, parse_mode="Markdown", reply_markup=kb)
    except Exception as e:
        logging.error(f"Failed to notify admin: {e}")


@bot.callback_query_handler(func=lambda call: call.data.startswith("rzp_approve_") or call.data.startswith("rzp_reject_"))
def handle_admin_rzp_decision(call):
    if str(call.from_user.id) != str(ADMIN_ID):
        return bot.answer_callback_query(call.id, "Only Admin can do this!", show_alert=True)

    parts = call.data.split("_", 3)
    action = parts[1]
    target_user_id = parts[2]
    plan_key = parts[3]
    plan = RAZORPAY_PLANS.get(plan_key)

    if action == "reject":
        bot.edit_message_text(f"❌ *Payment Rejected* for `{target_user_id}` ({plan['name']}).", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="Markdown")
        try:
            bot.send_message(int(target_user_id), "❌ Aapki payment verify nahi ho saki. Kripya sahi payment karke dubara try karein ya Admin se contact karein.")
        except Exception:
            pass
        return bot.answer_callback_query(call.id, "Rejected!")

    now = datetime.utcnow()
    user_doc = admissions_col.find_one({"userId": str(target_user_id)}) if admissions_col is not None else None
    base_time = now
    if user_doc and user_doc.get("expiresAt") and user_doc["expiresAt"] > now:
        base_time = user_doc["expiresAt"]

    expires_at = base_time + timedelta(days=plan["days"])

    if admissions_col is not None:
        update_fields = {
            "activePlan": plan_key,
            "planStatus": "ACTIVE",
            "expiresAt": expires_at,
            "lastPaidAt": now,
        }
        if plan_key == "trial_20":
            update_fields["hasUsedTrial20"] = True
        elif plan_key == "monthly_30":
            update_fields["hasUsedMonthly30"] = True

        admissions_col.update_one(
            {"userId": str(target_user_id)},
            {"$set": update_fields},
            upsert=True
        )

    invite_link = ""
    try:
        link_obj = bot.create_chat_invite_link(
            GROUP_CHAT_ID,
            member_limit=1,
            expire_date=int(time.time()) + 86400
        )
        invite_link = link_obj.invite_link
    except Exception as e:
        logging.error(f"Invite link error: {e}")

    bot.edit_message_text(
        f"✅ *Approved!* `{target_user_id}`\n📦 Plan: {plan['name']}\n⏳ Expiry: {expires_at.strftime('%d %b %Y %H:%M UTC')}",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id,
        parse_mode="Markdown"
    )

    msg_to_student = (
        f"🎉 *Payment Approved! Welcome to अंतिम प्रहार™*\n\n"
        f"📦 *Plan:* {plan['name']} (₹{plan['amount']})\n"
        f"⏳ *Valid For:* {plan['days']} Days\n\n"
    )
    if invite_link:
        msg_to_student += f"👉 *Group Join Link (Single-Use):*\n{invite_link}\n\n"
    msg_to_student += "⚠️ _Expiry ke baad aapka access automatically remove ho jayega._"

    try:
        bot.send_message(int(target_user_id), msg_to_student, parse_mode="Markdown")
    except Exception as e:
        logging.error(f"Could not DM student {target_user_id}: {e}")

    bot.answer_callback_query(call.id, "Approved & Link Sent!")


def auto_kick_expired_members():
    """Background worker: har 10 min mein expired members ko group se remove karega."""
    while True:
        time.sleep(600)
        if admissions_col is None:
            continue
        try:
            now = datetime.utcnow()
            expired_users = admissions_col.find({
                "planStatus": "ACTIVE",
                "expiresAt": {"$lte": now}
            })
            for doc in expired_users:
                uid = doc.get("userId")
                if not uid or uid == "system_init":
                    continue
                try:
                    bot.ban_chat_member(GROUP_CHAT_ID, int(uid))
                    bot.unban_chat_member(GROUP_CHAT_ID, int(uid))
                    bot.send_message(
                        int(uid),
                        "⚠️ *अंतिम प्रहार™ Batch Notice*\n\n"
                        "Aapka batch access samapt ho gaya hai aur aapko group se remove kar diya gaya hai.\n"
                        "Dobara judne ke liye /pay likhkar ₹30 ya ₹99 wala plan lein!",
                        parse_mode="Markdown"
                    )
                except Exception as e:
                    logging.warning(f"Auto-kick error for {uid}: {e}")

                admissions_col.update_one(
                    {"_id": doc["_id"]},
                    {"$set": {"planStatus": "EXPIRED", "kickedAt": now}}
                )
        except Exception as e:
            logging.error(f"Auto-kick loop error: {e}")
