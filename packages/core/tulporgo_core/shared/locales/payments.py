"""Payment and subscription texts (workstream W4). "uz" is current Latin with plain '; other scripts are derived.
Prices only from decision 10 (29 000 / 59 000 / 99 000 so'm per month). Amounts, dates, references and card numbers
are always passed as {placeholders} so the alphabet converter never touches them."""

TEXTS = {
    # --- plans (decision 10) ---
    "pay.plan.basic": {"uz": "Asosiy", "ru": "Базовый", "en": "Basic"},
    "pay.plan.pro": {"uz": "Pro", "ru": "Pro", "en": "Pro"},
    "pay.plan.business": {"uz": "Biznes", "ru": "Бизнес", "en": "Business"},
    "pay.plan.pro.info": {
        "uz": "avto-e'lon, 15 guruhgacha",
        "ru": "авто-объявления, до 15 групп",
        "en": "auto-posting, up to 15 groups",
    },
    "pay.plan.business.info": {
        "uz": "cheksiz guruh, ustuvorlik",
        "ru": "без лимита групп, приоритет",
        "en": "unlimited groups, priority",
    },
    "pay.btn.plan": {
        "uz": "{plan} — {price} so'm/oy",
        "ru": "{plan} — {price} сум/мес.",
        "en": "{plan} — {price} UZS/mo",
    },
    "pay.btn.months": {
        "uz": "{n} oy — {price} so'm",
        "ru": "{n} мес. — {price} сум",
        "en": "{n} mo. — {price} UZS",
    },
    # --- /obuna ---
    "pay.driver_only": {
        "uz": "Obuna faqat haydovchilar uchun. Avval haydovchi sifatida ro'yxatdan o'ting.",
        "ru": "Подписка только для водителей. Сначала зарегистрируйтесь как водитель.",
        "en": "Subscriptions are for drivers only. Register as a driver first.",
    },
    "pay.status.free": {
        "uz": "\U0001f381 <b>Hozir hamma narsa bepul</b> — {date} gacha.\nTo'lov kerak emas, barcha imkoniyatlar ochiq.",
        "ru": "\U0001f381 <b>Сейчас всё бесплатно</b> — до {date}.\nПлатить не нужно, все возможности открыты.",
        "en": "\U0001f381 <b>Everything is free right now</b> — until {date}.\nNo payment needed, all features are open.",
    },
    "pay.status.active": {
        "uz": "✅ <b>Obuna faol</b>\nTarif: {plan}\nMuddati: {date} gacha",
        "ru": "✅ <b>Подписка активна</b>\nТариф: {plan}\nДо: {date}",
        "en": "✅ <b>Subscription active</b>\nPlan: {plan}\nUntil: {date}",
    },
    "pay.status.inactive": {
        "uz": "⚠️ <b>Obuna faol emas.</b> Davom etish uchun tarif tanlang.",
        "ru": "⚠️ <b>Подписка не активна.</b> Выберите тариф, чтобы продолжить.",
        "en": "⚠️ <b>No active subscription.</b> Pick a plan to continue.",
    },
    "pay.choose_plan": {"uz": "Tarifni tanlang:", "ru": "Выберите тариф:", "en": "Choose a plan:"},
    "pay.choose_months": {
        "uz": "<b>{plan}</b> — necha oyga?",
        "ru": "<b>{plan}</b> — на сколько месяцев?",
        "en": "<b>{plan}</b> — for how many months?",
    },
    "pay.choose_provider": {
        "uz": "<b>{plan}</b>, {months} oy — {price} so'm.\nTo'lov usulini tanlang:",
        "ru": "<b>{plan}</b>, {months} мес. — {price} сум.\nВыберите способ оплаты:",
        "en": "<b>{plan}</b>, {months} mo. — {price} UZS.\nChoose a payment method:",
    },
    "pay.no_providers": {
        "uz": "To'lov usullari hali ulanmagan. Keyinroq urinib ko'ring.",
        "ru": "Способы оплаты ещё не подключены. Попробуйте позже.",
        "en": "No payment methods are connected yet. Please try later.",
    },
    "pay.provider.p2p": {"uz": "Kartaga o'tkazma", "ru": "Перевод на карту", "en": "Card transfer"},
    "pay.provider.stars": {"uz": "Telegram Stars", "ru": "Telegram Stars", "en": "Telegram Stars"},
    "pay.provider.click": {"uz": "Click", "ru": "Click", "en": "Click"},
    "pay.provider.payme": {"uz": "Payme", "ru": "Payme", "en": "Payme"},
    "pay.provider.other": {"uz": "Boshqa usul", "ru": "Другой способ", "en": "Other method"},
    "pay.free_period_no_checkout": {
        "uz": "Hozir hamma narsa bepul — to'lov kerak emas.",
        "ru": "Сейчас всё бесплатно — платить не нужно.",
        "en": "Everything is free right now — no payment needed.",
    },
    "pay.provider_unavailable": {
        "uz": "Bu to'lov usuli hozir mavjud emas.",
        "ru": "Этот способ оплаты сейчас недоступен.",
        "en": "This payment method is not available right now.",
    },
    # --- checkout screens ---
    "pay.btn.pay_url": {"uz": "To'lash", "ru": "Оплатить", "en": "Pay"},
    "pay.url.text": {
        "uz": "<b>{plan}</b>, {months} oy — {price} so'm.\nTo'lash uchun tugmani bosing. To'lov tasdiqlangach xabar keladi.",
        "ru": "<b>{plan}</b>, {months} мес. — {price} сум.\nНажмите кнопку для оплаты. После подтверждения придёт сообщение.",
        "en": "<b>{plan}</b>, {months} mo. — {price} UZS.\nTap the button to pay. You will get a message once it is confirmed.",
    },
    "pay.stars.text": {
        "uz": "<b>{plan}</b>, {months} oy — {stars} Stars.\nTo'lash uchun hisob-fakturadagi tugmani bosing.",
        "ru": "<b>{plan}</b>, {months} мес. — {stars} Stars.\nНажмите кнопку в счёте для оплаты.",
        "en": "<b>{plan}</b>, {months} mo. — {stars} Stars.\nTap the button in the invoice to pay.",
    },
    "pay.stars.invoice_title": {
        "uz": "TulporGo — {plan}",
        "ru": "TulporGo — {plan}",
        "en": "TulporGo — {plan}",
    },
    "pay.stars.invoice_desc": {
        "uz": "{plan} obunasi, {months} oy",
        "ru": "Подписка {plan}, {months} мес.",
        "en": "{plan} subscription, {months} mo.",
    },
    "pay.stars.label": {"uz": "Obuna", "ru": "Подписка", "en": "Subscription"},
    "pay.stars.btn_recurring": {
        "uz": "Har oy avtomatik (Stars)",
        "ru": "Каждый месяц автоматически (Stars)",
        "en": "Monthly auto-renew (Stars)",
    },
    "pay.stars.recurring_text": {
        "uz": "Har 30 kunda {stars} Stars avtomatik yechiladi. Telegram sozlamalarida istalgan vaqt bekor qilish mumkin.",
        "ru": "Каждые 30 дней списывается {stars} Stars автоматически. Отменить можно в настройках Telegram.",
        "en": "{stars} Stars are charged automatically every 30 days. You can cancel in Telegram settings.",
    },
    "pay.stars.rejected": {
        "uz": "To'lovni tasdiqlab bo'lmadi. Obunani qaytadan boshlang: /obuna",
        "ru": "Не удалось подтвердить платёж. Начните заново: /obuna",
        "en": "The payment could not be confirmed. Start again: /obuna",
    },
    "pay.stars.sub_canceled": {
        "uz": "Stars obunasi bekor qilindi. Muddat tugagach avtomatik yangilanmaydi.",
        "ru": "Подписка Stars отменена. После окончания срока автопродления не будет.",
        "en": "The Stars subscription was cancelled. It will not renew after the current period.",
    },
    "pay.stars.sub_active": {
        "uz": "Stars obunasi qayta yoqildi.",
        "ru": "Подписка Stars снова включена.",
        "en": "The Stars subscription was re-enabled.",
    },
    "pay.stars.sub_failed": {
        "uz": "Stars obunasi uchun to'lov o'tmadi. Obunani qo'lda yangilang: /obuna",
        "ru": "Платёж по подписке Stars не прошёл. Продлите вручную: /obuna",
        "en": "The Stars subscription payment failed. Renew manually: /obuna",
    },
    # --- P2P ---
    "pay.p2p.instructions": {
        "uz": "<b>Kartaga o'tkazma</b>\nTarif: {plan}, {months} oy\nSumma: <b>{price} so'm</b>\nKarta: <code>{card}</code>\nEgasi: {holder}\nIzoh (to'lov raqami): <code>{ref}</code>\n\nO'tkazgach, chek rasmini yuboring.",
        "ru": "<b>Перевод на карту</b>\nТариф: {plan}, {months} мес.\nСумма: <b>{price} сум</b>\nКарта: <code>{card}</code>\nВладелец: {holder}\nКомментарий (номер платежа): <code>{ref}</code>\n\nПосле перевода отправьте фото чека.",
        "en": "<b>Card transfer</b>\nPlan: {plan}, {months} mo.\nAmount: <b>{price} UZS</b>\nCard: <code>{card}</code>\nHolder: {holder}\nNote (payment reference): <code>{ref}</code>\n\nAfter the transfer, send the receipt photo.",
    },
    "pay.p2p.btn_receipt": {"uz": "Chek yuborish", "ru": "Отправить чек", "en": "Send receipt"},
    "pay.p2p.send_receipt": {
        "uz": "Chek rasmini (skrinshot) shu yerga yuboring.",
        "ru": "Отправьте сюда фото чека (скриншот).",
        "en": "Send the receipt photo (screenshot) here.",
    },
    "pay.p2p.need_photo": {
        "uz": "Iltimos, chek rasmini yuboring (rasm sifatida).",
        "ru": "Пожалуйста, отправьте фото чека (как изображение).",
        "en": "Please send the receipt as a photo.",
    },
    "pay.p2p.received": {
        "uz": "Chek qabul qilindi. Administrator tekshirgach xabar beramiz.",
        "ru": "Чек получен. Мы сообщим, когда администратор проверит.",
        "en": "Receipt received. We will tell you once an admin has checked it.",
    },
    "pay.p2p.already_submitted": {
        "uz": "Bu to'lov uchun chek allaqachon yuborilgan — tekshirilmoqda.",
        "ru": "Чек по этому платежу уже отправлен — идёт проверка.",
        "en": "A receipt for this payment was already sent — it is being checked.",
    },
    "pay.p2p.closed": {
        "uz": "Bu to'lov yopilgan. Yangisini boshlang: /obuna",
        "ru": "Этот платёж закрыт. Начните новый: /obuna",
        "en": "This payment is closed. Start a new one: /obuna",
    },
    "pay.p2p.rejected": {
        "uz": "To'lov tasdiqlanmadi. Savol bo'lsa administratorga yozing yoki qaytadan urinib ko'ring: /obuna",
        "ru": "Платёж не подтверждён. Напишите администратору или попробуйте снова: /obuna",
        "en": "The payment was not confirmed. Contact an admin or try again: /obuna",
    },
    # --- admin review ---
    "pay.admin.review": {
        "uz": "<b>P2P to'lov #{id}</b>\nHaydovchi: {name} (<code>{tg_id}</code>)\nTarif: {plan}, {months} oy\nSumma: {price} so'm\nIzoh: <code>{ref}</code>",
        "ru": "<b>P2P-платёж #{id}</b>\nВодитель: {name} (<code>{tg_id}</code>)\nТариф: {plan}, {months} мес.\nСумма: {price} сум\nКомментарий: <code>{ref}</code>",
        "en": "<b>P2P payment #{id}</b>\nDriver: {name} (<code>{tg_id}</code>)\nPlan: {plan}, {months} mo.\nAmount: {price} UZS\nNote: <code>{ref}</code>",
    },
    "pay.admin.btn_approve": {"uz": "Tasdiqlash", "ru": "Подтвердить", "en": "Approve"},
    "pay.admin.btn_reject": {"uz": "Rad etish", "ru": "Отклонить", "en": "Reject"},
    "pay.admin.only": {
        "uz": "Faqat administratorlar uchun.",
        "ru": "Только для администраторов.",
        "en": "Admins only.",
    },
    "pay.admin.approved": {"uz": "✅ Tasdiqlandi", "ru": "✅ Подтверждено", "en": "✅ Approved"},
    "pay.admin.rejected": {"uz": "❌ Rad etildi", "ru": "❌ Отклонено", "en": "❌ Rejected"},
    "pay.admin.already": {
        "uz": "Allaqachon ko'rib chiqilgan.",
        "ru": "Уже рассмотрено.",
        "en": "Already reviewed.",
    },
    "pay.admin.not_reviewable": {
        "uz": "Bu to'lov hozir tekshiruvda emas.",
        "ru": "Этот платёж сейчас не на проверке.",
        "en": "This payment is not under review.",
    },
    # --- success / reminders ---
    "pay.success": {
        "uz": "✅ To'lov qabul qilindi! Tarif: {plan}. Obuna {date} gacha.",
        "ru": "✅ Платёж принят! Тариф: {plan}. Подписка до {date}.",
        "en": "✅ Payment received! Plan: {plan}. Subscription until {date}.",
    },
    "pay.reminder": {
        "uz": "⏳ Obunangiz {date} da tugaydi. Uzilmaslik uchun yangilang: /obuna",
        "ru": "⏳ Подписка заканчивается {date}. Продлите, чтобы не прерываться: /obuna",
        "en": "⏳ Your subscription ends on {date}. Renew to avoid a gap: /obuna",
    },
    "pay.btn.renew": {"uz": "Yangilash", "ru": "Продлить", "en": "Renew"},
    "pay.btn.months_n": {"uz": "{n} oy", "ru": "{n} мес.", "en": "{n} mo."},
    # --- terms, support, refunds (Telegram Stars rules) ---
    "pay.terms.accept": {
        "uz": '<b>{plan}</b>, {months} oy — {price}.\nTo\'lash orqali siz <a href="{url}">foydalanish shartlari</a>ga rozilik bildirasiz.',
        "ru": '<b>{plan}</b>, {months} мес. — {price}.\nОплачивая, вы принимаете <a href="{url}">условия использования</a>.',
        "en": '<b>{plan}</b>, {months} mo. — {price}.\nBy paying you accept the <a href="{url}">terms of use</a>.',
    },
    "pay.terms.btn_read": {
        "uz": "Shartlarni o'qish",
        "ru": "Читать условия",
        "en": "Read the terms",
    },
    "pay.terms.btn_confirm": {
        "uz": "Roziman, davom etish",
        "ru": "Согласен, продолжить",
        "en": "I accept, continue",
    },
    "pay.terms.text": {
        "uz": 'Foydalanish shartlari: <a href="{url}">{url}</a>',
        "ru": 'Условия использования: <a href="{url}">{url}</a>',
        "en": 'Terms of use: <a href="{url}">{url}</a>',
    },
    "pay.support.intro": {
        "uz": "To'lov bo'yicha yordam: muammoingizni bitta xabarda yozing (to'lov raqami bo'lsa, qo'shing). Administratorlarga yuboramiz va shu yerda javob beramiz. Bekor qilish: /obuna",
        "ru": "Помощь по оплате: опишите проблему одним сообщением (с номером платежа, если есть). Мы передадим администраторам и ответим здесь. Отмена: /obuna",
        "en": "Payment help: describe the problem in one message (with the payment number if you have it). We pass it to the admins and reply here. Cancel: /obuna",
    },
    "pay.support.sent": {
        "uz": "Xabaringiz administratorlarga yuborildi. Javobni shu yerda olasiz.",
        "ru": "Сообщение передано администраторам. Ответ придёт сюда.",
        "en": "Your message was sent to the admins. You will get the reply here.",
    },
    "pay.support.need_text": {
        "uz": "Iltimos, muammoni matn bilan yozing.",
        "ru": "Пожалуйста, опишите проблему текстом.",
        "en": "Please describe the problem in text.",
    },
    "pay.support.from_user": {
        "uz": "<b>To'lov yordami</b> [support:{tg_id}]\nFoydalanuvchi: {name} (<code>{tg_id}</code>)\nTo'lovlar: {payments}\n\n{text}\n\nJavob berish uchun shu xabarga reply qiling.",
        "ru": "<b>Помощь по оплате</b> [support:{tg_id}]\nПользователь: {name} (<code>{tg_id}</code>)\nПлатежи: {payments}\n\n{text}\n\nЧтобы ответить, сделайте reply на это сообщение.",
        "en": "<b>Payment support</b> [support:{tg_id}]\nUser: {name} (<code>{tg_id}</code>)\nPayments: {payments}\n\n{text}\n\nReply to this message to answer.",
    },
    "pay.support.reply": {
        "uz": "Administrator javobi:\n{text}",
        "ru": "Ответ администратора:\n{text}",
        "en": "Admin reply:\n{text}",
    },
    "pay.support.reply_sent": {
        "uz": "Javob yuborildi.",
        "ru": "Ответ отправлен.",
        "en": "Reply sent.",
    },
    "pay.refund.usage": {
        "uz": "Foydalanish: /refund [to'lov raqami]",
        "ru": "Использование: /refund [номер платежа]",
        "en": "Usage: /refund [payment id]",
    },
    "pay.refund.done": {
        "uz": "\u2705 To'lov #{id} qaytarildi (Stars).",
        "ru": "\u2705 Платёж #{id} возвращён (Stars).",
        "en": "\u2705 Payment #{id} refunded (Stars).",
    },
    "pay.refund.already": {
        "uz": "To'lov #{id} allaqachon qaytarilgan.",
        "ru": "Платёж #{id} уже возвращён.",
        "en": "Payment #{id} was already refunded.",
    },
    "pay.refund.refused": {
        "uz": "Qaytarib bo'lmaydi: to'lov topilmadi, Stars emas yoki to'lanmagan.",
        "ru": "Вернуть нельзя: платёж не найден, не Stars или не оплачен.",
        "en": "Cannot refund: payment not found, not Stars, or not paid.",
    },
    "pay.refund.failed": {
        "uz": "Telegram qaytarishni rad etdi. Keyinroq urinib ko'ring.",
        "ru": "Telegram отклонил возврат. Попробуйте позже.",
        "en": "Telegram refused the refund. Try again later.",
    },
    "pay.refund.user_notice": {
        "uz": "Stars to'lovingiz qaytarildi. Obuna muddati shunga mos qisqartirildi.",
        "ru": "Платёж Stars возвращён. Срок подписки соответственно сокращён.",
        "en": "Your Stars payment was refunded. The subscription period was shortened accordingly.",
    },
}
