"""Bot texts (workstream W1). "uz" is current Latin with plain ' — uz_new/uz_latn/uz_cyrl are derived automatically.
HTML tags and {placeholders} are protected by the converter. `bot.start` and `bot.cmd.*` are the approved texts of
decision 40 (content/i18n/build/telegram_texts.json); a test compares them."""


def _t(uz: str, ru: str, en: str) -> dict[str, str]:
    return {"uz": uz, "ru": ru, "en": en}


TEXTS = {
    # ---- approved (decision 40) ----
    "bot.start": _t(
        "Xush kelibsiz! 👋\nQayerga borasiz? «Taksi chaqirish» tugmasini bosing yoki yo'nalishni yozing, masalan: "
        "Qo'shrabot → Samarqand.\nHaydovchilarning takliflari shu yerga keladi.",
        "Добро пожаловать! 👋\nКуда едем? Нажмите «Вызвать такси» или напишите маршрут, например: Кошрабад → "
        "Самарканд.\nПредложения водителей придут сюда.",
        "Welcome! 👋\nWhere are you going? Tap «Order a taxi» or type your route, e.g. Qoshrabot → Samarkand.\n"
        "Drivers' offers will arrive here.",
    ),
    "bot.cmd.start": _t(
        "Boshlash va taksi chaqirish", "Начать и вызвать такси", "Start and order a taxi"
    ),
    "bot.cmd.qatnovlarim": _t("Mening qatnovlarim", "Мои поездки", "My trips"),
    "bot.cmd.til": _t("Tilni o'zgartirish", "Сменить язык", "Change language"),
    "bot.cmd.yordam": _t("Yordam va savollar", "Помощь и вопросы", "Help and questions"),
    "bot.cmd.elon": _t(
        "E'lon berish (haydovchilar uchun)",
        "Разместить объявление (для водителей)",
        "Post a ride offer (drivers)",
    ),
    "bot.cmd.obuna": _t("Obuna va tariflar", "Подписка и тарифы", "Subscription and plans"),
    # ---- language, help, shared words ----
    "bot.lang.pick": _t("Tilni tanlang:", "Выберите язык:", "Choose a language:"),
    "bot.lang.saved": _t("Til saqlandi ✅", "Язык сохранён ✅", "Language saved ✅"),
    "bot.help": _t(
        "<b>Yordam</b>\nTaksi chaqirish: /start. Qatnovlaringiz: /qatnovlarim. Tilni o'zgartirish: /til.\n"
        "Savollaringiz bo'lsa, savol-javob guruhimizga yozing. Muammo bo'lsa, shikoyat yuboring.",
        "<b>Помощь</b>\nВызвать такси: /start. Ваши поездки: /qatnovlarim. Сменить язык: /til.\n"
        "Есть вопросы — напишите в нашу группу вопросов и ответов. Если что-то пошло не так, отправьте жалобу.",
        "<b>Help</b>\nOrder a taxi: /start. Your trips: /qatnovlarim. Change language: /til.\n"
        "Questions? Ask in our questions group. If something went wrong, send a complaint.",
    ),
    "bot.hint.cmd": _t(
        "Davom etish uchun {cmd} buyrug'ini yuboring.",
        "Чтобы продолжить, отправьте команду {cmd}.",
        "To continue, send the {cmd} command.",
    ),
    "bot.stale": _t(
        "Bu tugma eskirgan. /start ni bosing.",
        "Эта кнопка устарела. Нажмите /start.",
        "This button is out of date. Press /start.",
    ),
    "bot.when_now": _t("hozir", "сейчас", "now"),
    "bot.seats_n": _t("{n} kishi", "{n} чел.", "{n} seat(s)"),
    "bot.price_hint": _t(
        "O'rtacha narx: ~{price}", "Средняя цена: ~{price}", "Typical price: ~{price}"
    ),
    "bot.rating_new": _t("⭐ yangi", "⭐ новый", "⭐ new"),
    "bot.verified": _t("Tasdiqlangan", "Проверен", "Verified"),
    "bot.women_marker": _t("Ayol yo'lovchi", "Пассажирка", "Woman passenger"),
    "bot.women.on": _t(
        "Belgi yoqildi: haydovchilar so'rovlaringizda «ayol yo'lovchi» belgisini ko'radi.",
        "Метка включена: водители увидят «пассажирка» в ваших заявках.",
        'Marker on: drivers will see "woman passenger" on your requests.',
    ),
    "bot.women.off": _t("Belgi o'chirildi.", "Метка выключена.", "Marker off."),
    "bot.share_text": _t(
        "Men TulporGo orqali ketyapman. Qatnovimni kuzating:",
        "Я еду через TulporGo. Следите за поездкой:",
        "I am riding with TulporGo. Follow my trip:",
    ),
    "bot.tag.verified": _t("Tasdiqlangan", "Tasdiqlangan", "Tasdiqlangan"),
    "bot.tag.ambassador": _t("Elchi", "Elchi", "Elchi"),
    # ---- buttons ----
    "bot.btn.order": _t("Taksi chaqirish", "Вызвать такси", "Order a taxi"),
    "bot.btn.driver": _t("Haydovchiman", "Я водитель", "I'm a driver"),
    "bot.btn.miniapp": _t("Xarita (Mini App)", "Карта (Mini App)", "Map (Mini App)"),
    "bot.btn.skip": _t("O'tkazib yuborish", "Пропустить", "Skip"),
    "bot.btn.confirm": _t("Tasdiqlash", "Подтвердить", "Confirm"),
    "bot.btn.change": _t("Tugmalar bilan o'zgartirish", "Изменить кнопками", "Change with buttons"),
    "bot.btn.cancel_request": _t("So'rovni bekor qilish", "Отменить заявку", "Cancel request"),
    "bot.btn.make_offer": _t("Taklif berish", "Предложить цену", "Make an offer"),
    "bot.btn.other_price": _t("Boshqa narx", "Другая цена", "Other price"),
    "bot.btn.withdraw": _t("Taklifni qaytarish", "Отозвать предложение", "Withdraw offer"),
    "bot.btn.accept": _t("Qabul qilish", "Принять", "Accept"),
    "bot.btn.counter": _t("Narx taklif qilish", "Предложить свою цену", "Counter-offer"),
    "bot.btn.decline": _t("Rad etish", "Отклонить", "Decline"),
    "bot.btn.start_trip": _t("Qatnovni boshlash", "Начать поездку", "Start trip"),
    "bot.btn.complete": _t("Yakunlash", "Завершить", "Complete"),
    "bot.btn.cancel_trip": _t("Bekor qilish", "Отменить", "Cancel"),
    "bot.btn.cancel_yes": _t("Ha, bekor qilish", "Да, отменить", "Yes, cancel"),
    "bot.btn.share": _t("Qatnovni ulashish", "Поделиться поездкой", "Share trip"),
    "bot.btn.write_driver": _t("Haydovchiga yozish", "Написать водителю", "Message the driver"),
    "bot.btn.complaint": _t("Shikoyat yozish", "Написать жалобу", "Write a complaint"),
    "bot.btn.women": _t("Ayol yo'lovchi belgisi", "Метка «пассажирка»", "Woman passenger marker"),
    "bot.btn.qa_chat": _t("Savol-javob guruhi", "Группа вопросов", "Questions group"),
    "bot.btn.channel": _t("Kanal", "Канал", "Channel"),
    "bot.btn.send_phone": _t(
        "Telefon raqamni yuborish", "Отправить номер телефона", "Share phone number"
    ),
    "bot.btn.docs": _t("Hujjat yuklash", "Загрузить документы", "Upload documents"),
    # ---- order: places, time, seats, note, confirm ----
    "bot.place.ask_f": _t(
        "<b>Qayerdan ketasiz?</b> Tumanni tanlang:",
        "<b>Откуда едете?</b> Выберите район:",
        "<b>Where from?</b> Pick a district:",
    ),
    "bot.place.ask_t": _t(
        "<b>Qayerga borasiz?</b> Tumanni tanlang:",
        "<b>Куда едете?</b> Выберите район:",
        "<b>Where to?</b> Pick a district:",
    ),
    "bot.place.ask_h": _t(
        "<b>Qaysi tumanda ishlaysiz?</b> (ixtiyoriy)",
        "<b>В каком районе работаете?</b> (по желанию)",
        "<b>Which district do you work in?</b> (optional)",
    ),
    "bot.place.type_hint": _t(
        "Yoki joy nomini yozing.", "Или напишите название.", "Or type a name."
    ),
    "bot.place.whole": _t("butun tuman", "весь район", "whole district"),
    "bot.place.results": _t("Topilganlar:", "Найдено:", "Found:"),
    "bot.place.none": _t(
        "Hech narsa topilmadi. Boshqacha yozing yoki ro'yxatdan tanlang.",
        "Ничего не найдено. Напишите иначе или выберите из списка.",
        "Nothing found. Try another spelling or pick from the list.",
    ),
    "bot.place.use_typed": _t("«{text}» ni ishlatish", "Использовать «{text}»", 'Use "{text}"'),
    "bot.time.ask": _t(
        "<b>Qachon ketasiz?</b>", "<b>Когда выезжаете?</b>", "<b>When do you leave?</b>"
    ),
    "bot.time.now": _t("Hozir", "Сейчас", "Now"),
    "bot.time.today": _t("Bugun", "Сегодня", "Today"),
    "bot.time.tomorrow": _t("Ertaga", "Завтра", "Tomorrow"),
    "bot.time.pick_hour": _t(
        "Soatni tanlang yoki vaqtni yozing (masalan 07:30):",
        "Выберите час или напишите время (например 07:30):",
        "Pick the hour or type the time (e.g. 07:30):",
    ),
    "bot.time.pick_min": _t(
        "{hour}:__ — daqiqani tanlang:",
        "{hour}:__ — выберите минуты:",
        "{hour}:__ — pick the minutes:",
    ),
    "bot.time.bad": _t(
        "Vaqtni 07:30 ko'rinishida yozing.",
        "Напишите время в формате 07:30.",
        "Type the time like 07:30.",
    ),
    "bot.seats.ask": _t(
        "<b>Necha kishi?</b> Boshqa son bo'lsa, raqam yozing.",
        "<b>Сколько человек?</b> Если больше — напишите число.",
        "<b>How many people?</b> For more, type a number.",
    ),
    "bot.seats.bad": _t(
        "1 dan 8 gacha raqam yozing.", "Напишите число от 1 до 8.", "Type a number from 1 to 8."
    ),
    "bot.note.ask": _t(
        "Haydovchiga izoh yozing (masalan, yuk bor) yoki o'tkazib yuboring.",
        "Напишите комментарий водителю (например, есть багаж) или пропустите.",
        "Add a note for the driver (e.g. luggage) or skip.",
    ),
    "bot.order.confirm_title": _t("Buyurtmani tekshiring", "Проверьте заказ", "Check your order"),
    "bot.order.created": _t(
        "So'rov haydovchilarga yuborildi ✅\nTakliflar shu yerga keladi.",
        "Заявка отправлена водителям ✅\nПредложения придут сюда.",
        "Request sent to drivers ✅\nOffers will arrive here.",
    ),
    "bot.order.dismissed": _t("Bekor qilindi.", "Отменено.", "Cancelled."),
    "bot.order.expired": _t(
        "So'rovingiz muddati tugadi: {route}. Kerak bo'lsa, qayta yuboring.",
        "Срок вашей заявки истёк: {route}. При необходимости отправьте заново.",
        "Your request expired: {route}. Send it again if you still need a ride.",
    ),
    "bot.order.not_understood": _t(
        "Yo'nalishni tushunmadim. Masalan: Qo'shrabot → Samarqand 07:30. Yoki tugma bilan tanlang.",
        "Не удалось понять маршрут. Например: Кошрабад → Самарканд 07:30. Или выберите кнопками.",
        "I could not read the route. Try: Qoshrabot → Samarkand 07:30. Or use the buttons.",
    ),
    # ---- guest mode ----
    "bot.guest.title": _t("TulporGo taksi", "Такси TulporGo", "TulporGo taxi"),
    "bot.guest.finish": _t(
        "Buyurtmani yakunlash uchun tugmani bosing — haydovchilar takliflari shaxsiy chatga keladi.",
        "Нажмите кнопку, чтобы завершить заказ: предложения водителей придут в личный чат.",
        "Tap the button to finish the order: drivers' offers arrive in a private chat.",
    ),
    "bot.guest.button": _t("Buyurtmani yakunlash", "Завершить заказ", "Finish the order"),
    "bot.guest.not_understood": _t(
        "Yo'nalishni yozing, masalan: Qo'shrabot → Samarqand 07:30. Botni ochish uchun tugmani bosing.",
        "Напишите маршрут, например: Кошрабад → Самарканд 07:30. Нажмите кнопку, чтобы открыть бота.",
        "Write the route, e.g. Qoshrabot → Samarkand 07:30. Tap the button to open the bot.",
    ),
    # ---- drivers: new request, offers ----
    "bot.driver.new_request": _t("Yangi so'rov", "Новая заявка", "New request"),
    "bot.offer.pick_price": _t(
        "Narxni tanlang yoki o'zingiznikini yozing:",
        "Выберите цену или введите свою:",
        "Pick a price or type your own:",
    ),
    "bot.offer.type_price": _t(
        "Narxni so'mda yozing (masalan 40000):",
        "Напишите цену в сумах (например 40000):",
        "Type the price in so'm (e.g. 40000):",
    ),
    "bot.offer.sent": _t(
        "Taklifingiz yuborildi: {price}. Yo'lovchi javobini kuting.",
        "Ваше предложение отправлено: {price}. Ожидайте ответа пассажира.",
        "Offer sent: {price}. Wait for the passenger's answer.",
    ),
    "bot.offer.withdrawn": _t(
        "Taklif qaytarib olindi ({price}).",
        "Предложение отозвано ({price}).",
        "Offer withdrawn ({price}).",
    ),
    "bot.offer.title": _t("Haydovchi taklifi", "Предложение водителя", "Driver's offer"),
    "bot.offer.accepted": _t(
        "Taklif qabul qilindi: {price}. Qatnov kartochkasi yuboriladi.",
        "Предложение принято: {price}. Карточка поездки отправлена.",
        "Offer accepted: {price}. The trip card is on its way.",
    ),
    "bot.offer.declined": _t("Taklif rad etildi.", "Предложение отклонено.", "Offer declined."),
    "bot.offer.declined_driver": _t(
        "Yo'lovchi taklifingizni rad etdi: {route}.",
        "Пассажир отклонил ваше предложение: {route}.",
        "The passenger declined your offer: {route}.",
    ),
    "bot.offer.lost": _t(
        "Yo'lovchi boshqa haydovchini tanladi: {route}.",
        "Пассажир выбрал другого водителя: {route}.",
        "The passenger chose another driver: {route}.",
    ),
    "bot.counter.ask": _t(
        "Haydovchi narxi: {price}. O'zingiz taklif qilgan narxni yozing yoki tugmani bosing:",
        "Цена водителя: {price}. Напишите свою цену или нажмите кнопку:",
        "Driver's price: {price}. Type your price or tap a button:",
    ),
    "bot.counter.sent": _t(
        "Sizning narxingiz ({price}) haydovchiga yuborildi.",
        "Ваша цена ({price}) отправлена водителю.",
        "Your price ({price}) was sent to the driver.",
    ),
    "bot.counter.title": _t(
        "Yo'lovchi narx taklif qildi",
        "Пассажир предложил цену",
        "The passenger made a counter-offer",
    ),
    "bot.counter.yours": _t(
        "Sizning narxingiz: {price}", "Ваша цена: {price}", "Your price: {price}"
    ),
    "bot.counter.theirs": _t(
        "Yo'lovchi taklifi: {price}", "Предложение пассажира: {price}", "Passenger's price: {price}"
    ),
    "bot.counter.kept": _t(
        "Narxingiz ({price}) saqlandi. Yo'lovchiga xabar berildi.",
        "Ваша цена ({price}) сохранена. Пассажир уведомлён.",
        "Your price ({price}) stays. The passenger was told.",
    ),
    "bot.counter.refused": _t(
        "Haydovchi narxingizga rozi bo'lmadi. Avvalgi taklif kuchda:",
        "Водитель не согласился на вашу цену. Прежнее предложение в силе:",
        "The driver did not accept your price. The earlier offer stands:",
    ),
    # ---- trip ----
    "bot.trip.confirmed": _t("Qatnov tasdiqlandi", "Поездка подтверждена", "Trip confirmed"),
    "bot.trip.route": _t("Yo'nalish", "Маршрут", "Route"),
    "bot.trip.time": _t("Vaqt", "Время", "Time"),
    "bot.trip.price": _t("Narx", "Цена", "Price"),
    "bot.trip.car": _t("Mashina", "Машина", "Car"),
    "bot.trip.seats": _t("O'rinlar", "Мест", "Seats"),
    "bot.trip.driver": _t("Haydovchi", "Водитель", "Driver"),
    "bot.trip.passenger": _t("Yo'lovchi", "Пассажир", "Passenger"),
    "bot.trip.started_driver": _t("Qatnov boshlandi", "Поездка началась", "Trip started"),
    "bot.trip.started_passenger": _t(
        "Haydovchi qatnovni boshladi.", "Водитель начал поездку.", "The driver started the trip."
    ),
    "bot.trip.completed": _t("Qatnov yakunlandi", "Поездка завершена", "Trip completed"),
    "bot.trip.cancel_ask": _t("Qatnovni bekor qilasizmi?", "Отменить поездку?", "Cancel the trip?"),
    "bot.trip.cancelled": _t("Qatnov bekor qilindi.", "Поездка отменена.", "Trip cancelled."),
    "bot.trip.cancelled_by_passenger": _t(
        "Yo'lovchi qatnovni bekor qildi.",
        "Пассажир отменил поездку.",
        "The passenger cancelled the trip.",
    ),
    "bot.trip.cancelled_by_driver": _t(
        "Haydovchi qatnovni bekor qildi.",
        "Водитель отменил поездку.",
        "The driver cancelled the trip.",
    ),
    "bot.trip.cancelled_by_driver_reopened": _t(
        "Haydovchi qatnovni bekor qildi. So'rovingiz qayta ochildi, yangi takliflar keladi.",
        "Водитель отменил поездку. Ваша заявка снова открыта, придут новые предложения.",
        "The driver cancelled the trip. Your request is open again, new offers will arrive.",
    ),
    "bot.share.title": _t(
        "Yaqiningizning qatnovi", "Поездка вашего близкого", "A trip shared with you"
    ),
    "bot.share.status": _t("Holat", "Статус", "Status"),
    "bot.share.started": _t("Boshlangan vaqt", "Начало", "Started at"),
    "bot.rate.ask_driver": _t(
        "Qatnov yakunlandi. Haydovchi {who} ni baholang:",
        "Поездка завершена. Оцените водителя {who}:",
        "Trip complete. Rate the driver {who}:",
    ),
    "bot.rate.ask_passenger": _t(
        "Qatnov yakunlandi. Yo'lovchi {who} ni baholang:",
        "Поездка завершена. Оцените пассажира {who}:",
        "Trip complete. Rate the passenger {who}:",
    ),
    "bot.rate.thanks": _t(
        "Rahmat! Bahoyingiz: {stars} ⭐",
        "Спасибо! Ваша оценка: {stars} ⭐",
        "Thanks! Your rating: {stars} ⭐",
    ),
    "bot.complaint.ask": _t(
        "Muammoni yozing. Biz ko'rib chiqamiz.",
        "Опишите проблему. Мы разберёмся.",
        "Describe the problem. We will look into it.",
    ),
    "bot.complaint.thanks": _t(
        "Shikoyatingiz qabul qilindi. Rahmat.",
        "Жалоба принята. Спасибо.",
        "Complaint received. Thank you.",
    ),
    "bot.complaint.resolved": _t(
        "Shikoyat №{id} ko'rib chiqildi.",
        "Жалоба №{id} рассмотрена.",
        "Complaint #{id} was reviewed.",
    ),
    # ---- my trips ----
    "bot.my.title": _t("Qatnovlarim", "Мои поездки", "My trips"),
    "bot.my.open_requests": _t("Ochiq so'rovlar", "Открытые заявки", "Open requests"),
    "bot.my.trips": _t("Qatnovlar", "Поездки", "Trips"),
    "bot.my.offers": _t("Takliflarim", "Мои предложения", "My offers"),
    "bot.my.drive_trips": _t(
        "Haydovchi sifatidagi qatnovlar", "Поездки как водитель", "Trips as a driver"
    ),
    "bot.my.empty": _t("Hozircha hech narsa yo'q.", "Пока ничего нет.", "Nothing here yet."),
    "bot.my.request_cancelled": _t(
        "So'rov bekor qilindi.", "Заявка отменена.", "Request cancelled."
    ),
    # ---- referral ----
    "bot.ref.note": _t(
        "Siz taklif orqali keldingiz. Haydovchi sifatida ro'yxatdan o'tib, tasdiqlansangiz, ikkalangizga ham "
        "+{days} kun bepul beriladi.",
        "Вы пришли по приглашению. Если зарегистрируетесь водителем и пройдёте проверку, вам обоим добавят "
        "+{days} дней бесплатно.",
        "You came through an invitation. Register as a driver and get verified, and you both get "
        "+{days} free days.",
    ),
    "bot.ref.share": _t(
        "Do'stingizni taklif qiling: u haydovchi sifatida tasdiqlansa, ikkalangizga +{days} kun bepul beriladi "
        "va sizga «Elchi» belgisi qo'yiladi. Havolangiz:",
        "Пригласите друга: когда его проверят как водителя, вам обоим +{days} дней бесплатно, а вам "
        "присвоят метку «Elchi». Ваша ссылка:",
        "Invite a friend: when they are verified as a driver, you both get +{days} free days and you "
        'get the "Elchi" tag. Your link:',
    ),
    "bot.ref.granted": _t(
        "+{days} kun bepul qo'shildi (taklif bonusi).",
        "Добавлено +{days} дней бесплатно (бонус за приглашение).",
        "+{days} free days added (invitation bonus).",
    ),
    # ---- driver registration and panel ----
    "bot.reg.phone": _t(
        "Haydovchi bo'lish uchun telefon raqamingizni pastdagi tugma bilan yuboring.",
        "Чтобы стать водителем, отправьте номер телефона кнопкой ниже.",
        "To become a driver, share your phone number with the button below.",
    ),
    "bot.reg.phone_only_button": _t(
        "Iltimos, pastdagi tugma orqali o'z raqamingizni yuboring.",
        "Пожалуйста, отправьте свой номер кнопкой ниже.",
        "Please share your own number with the button below.",
    ),
    "bot.reg.contact_not_own": _t(
        "Bu sizning raqamingiz emas. O'z raqamingizni yuboring.",
        "Это не ваш номер. Отправьте свой номер.",
        "That is not your number. Share your own.",
    ),
    "bot.reg.make": _t(
        "Mashina rusumi? (masalan, Cobalt)",
        "Марка машины? (например, Cobalt)",
        "Car make? (e.g. Cobalt)",
    ),
    "bot.reg.color": _t("Mashina rangi?", "Цвет машины?", "Car colour?"),
    "bot.reg.plate": _t(
        "Davlat raqami? (masalan, 30 A 123 BC)",
        "Госномер? (например, 30 A 123 BC)",
        "Plate number? (e.g. 30 A 123 BC)",
    ),
    "bot.reg.seats": _t(
        "Yo'lovchi uchun nechta o'rin bor?",
        "Сколько мест для пассажиров?",
        "How many passenger seats?",
    ),
    "bot.reg.photo": _t(
        "Mashinaning rasmini yuboring.", "Отправьте фото машины.", "Send a photo of the car."
    ),
    "bot.reg.photo_only": _t(
        "Iltimos, rasm yuboring.", "Пожалуйста, отправьте фото.", "Please send a photo."
    ),
    "bot.reg.bad_text": _t(
        "Qisqaroq yozing (2–64 belgi).",
        "Напишите короче (2–64 символа).",
        "Keep it short (2–64 characters).",
    ),
    "bot.reg.done": _t(
        "Siz haydovchi sifatida ro'yxatdan o'tdingiz! So'rovlar shu yerga keladi.",
        "Вы зарегистрированы как водитель! Заявки будут приходить сюда.",
        "You are registered as a driver! Requests will arrive here.",
    ),
    "bot.drv.panel": _t("Haydovchi paneli", "Панель водителя", "Driver panel"),
    "bot.drv.not_verified": _t(
        "Hujjatlar yuborilmagan", "Документы не отправлены", "No documents sent"
    ),
    "bot.drv.docs_pending": _t(
        "Hujjatlar tekshirilmoqda", "Документы на проверке", "Documents under review"
    ),
    "bot.drv.already_verified": _t(
        "Siz allaqachon tasdiqlangansiz.", "Вы уже проверены.", "You are already verified."
    ),
    "bot.drv.verified_msg": _t(
        "Hujjatlaringiz tasdiqlandi. Endi profilingizda «Tasdiqlangan» belgisi bor.",
        "Ваши документы подтверждены. В профиле появилась метка «Проверен».",
        'Your documents are approved. Your profile now shows the "Verified" badge.',
    ),
    "bot.drv.free_period": _t(
        "Hozir hamma uchun bepul davr.",
        "Сейчас бесплатный период для всех.",
        "Everyone is free for now.",
    ),
    "bot.drv.until": _t("Obuna: {date} gacha", "Подписка до {date}", "Subscription until {date}"),
    "bot.drv.expired": _t(
        "Obuna muddati tugagan: /obuna",
        "Подписка закончилась: /obuna",
        "Subscription ended: /obuna",
    ),
    "bot.docs.license": _t(
        "Haydovchilik guvohnomasining rasmini yuboring.",
        "Отправьте фото водительского удостоверения.",
        "Send a photo of your driving licence.",
    ),
    "bot.docs.techpass": _t(
        "Endi texpasport rasmini yuboring.",
        "Теперь отправьте фото техпаспорта.",
        "Now send a photo of the vehicle registration.",
    ),
    "bot.docs.photo_only": _t(
        "Hujjatni rasm sifatida yuboring.",
        "Отправьте документ как фото.",
        "Send the document as a photo.",
    ),
    "bot.docs.sent": _t(
        "Hujjatlar tekshiruvga yuborildi. Natijani shu yerda yozamiz.",
        "Документы отправлены на проверку. Результат пришлём сюда.",
        "Documents sent for review. We will write the result here.",
    ),
    "bot.docs.rejected": _t(
        "Hujjatlar qabul qilinmadi. Aniqroq rasm yuboring.",
        "Документы не приняты. Отправьте более чёткие фото.",
        "Documents were not accepted. Please send clearer photos.",
    ),
    "bot.docs.download_failed": _t(
        "Rasmni qabul qilib bo'lmadi. Iltimos, hujjatni qayta yuboring.",
        "Не удалось получить фото. Пожалуйста, отправьте документ ещё раз.",
        "Could not receive the photo. Please send the document again.",
    ),
    # ---- admin ----
    "bot.admin.panel": _t("Admin paneli", "Панель администратора", "Admin panel"),
    "bot.admin.docs": _t("Hujjatlar", "Документы", "Documents"),
    "bot.admin.server_copy": _t("Server nusxasi", "Копия с сервера", "Server copy"),
    "bot.admin.server_copy_none": _t(
        "Serverda nusxa yo'q.", "На сервере копии нет.", "No copy on the server."
    ),
    "bot.admin.server_copy_caption": _t(
        "Server nusxasi: {kind} · haydovchi #{id}",
        "Копия с сервера: {kind} · водитель #{id}",
        "Server copy: {kind} · driver #{id}",
    ),
    "bot.admin.complaints": _t("Shikoyatlar", "Жалобы", "Complaints"),
    "bot.admin.block": _t("Bloklash", "Заблокировать", "Block"),
    "bot.admin.unblock": _t("Blokdan chiqarish", "Разблокировать", "Unblock"),
    "bot.admin.kpi": _t("KPI hozir", "KPI сейчас", "KPI now"),
    "bot.admin.none": _t("Hozircha hech narsa yo'q.", "Пока ничего нет.", "Nothing pending."),
    "bot.admin.approve": _t("Tasdiqlash", "Подтвердить", "Approve"),
    "bot.admin.reject": _t("Rad etish", "Отклонить", "Reject"),
    "bot.admin.approved": _t("Tasdiqlandi: {who}", "Подтверждено: {who}", "Approved: {who}"),
    "bot.admin.rejected": _t("Rad etildi", "Отклонено", "Rejected"),
    "bot.admin.accepted": _t("Asosli", "Обоснована", "Valid"),
    "bot.admin.rejected_c": _t("Asossiz", "Необоснована", "Not valid"),
    "bot.admin.done": _t("Tayyor", "Готово", "Done"),
    "bot.admin.resolution_ok": _t(
        "Shikoyat asosli deb topildi, choralar ko'rildi.",
        "Жалоба признана обоснованной, меры приняты.",
        "The complaint was found valid and action was taken.",
    ),
    "bot.admin.resolution_no": _t(
        "Shikoyat asossiz deb topildi.",
        "Жалоба признана необоснованной.",
        "The complaint was not found valid.",
    ),
    "bot.admin.new_docs": _t(
        "Yangi hujjatlar: {who}, {car}",
        "Новые документы: {who}, {car}",
        "New documents: {who}, {car}",
    ),
    "bot.admin.new_complaint": _t(
        "Yangi shikoyat №{id} ({who})", "Новая жалоба №{id} ({who})", "New complaint #{id} ({who})"
    ),
    "bot.admin.block_ask": _t(
        "Foydalanuvchining Telegram ID raqamini yoki @username ini yozing.",
        "Напишите Telegram ID или @username пользователя.",
        "Type the user's Telegram ID or @username.",
    ),
    "bot.admin.user_none": _t(
        "Foydalanuvchi topilmadi.", "Пользователь не найден.", "User not found."
    ),
    "bot.admin.is_blocked": _t("bloklangan", "заблокирован", "blocked"),
    "bot.admin.is_active": _t("faol", "активен", "active"),
    "bot.admin.blocked_done": _t("Bloklandi: {who}", "Заблокирован: {who}", "Blocked: {who}"),
    "bot.admin.unblocked_done": _t(
        "Blokdan chiqarildi: {who}", "Разблокирован: {who}", "Unblocked: {who}"
    ),
    # ---- statuses (requests, trips, offers) ----
    "bot.status.open": _t("ochiq", "открыта", "open"),
    "bot.status.matched": _t("kelishilgan", "согласована", "matched"),
    "bot.status.cancelled": _t("bekor qilingan", "отменена", "cancelled"),
    "bot.status.expired": _t("muddati tugagan", "истекла", "expired"),
    "bot.status.completed": _t("yakunlangan", "завершена", "completed"),
    "bot.status.confirmed": _t("tasdiqlangan", "подтверждена", "confirmed"),
    "bot.status.started": _t("yo'lda", "в пути", "on the way"),
    "bot.status.sent": _t("yuborilgan", "отправлено", "sent"),
    "bot.status.countered": _t("narx taklif qilingan", "встречная цена", "countered"),
    "bot.status.accepted": _t("qabul qilingan", "принято", "accepted"),
    "bot.status.declined": _t("rad etilgan", "отклонено", "declined"),
    "bot.status.withdrawn": _t("qaytarib olingan", "отозвано", "withdrawn"),
    # ---- errors: stable domain codes (tulporgo_core.shared.errors) → short, human texts ----
    "bot.privacy.menu": _t(
        "<b>Ma'lumotlarim</b>\nBu yerda TulporGo siz haqingizda saqlagan ma'lumotlarni yuklab olishingiz yoki o'chirishingiz mumkin.",
        "<b>Мои данные</b>\nЗдесь можно скачать или удалить данные, которые TulporGo хранит о вас.",
        "<b>My data</b>\nHere you can download or delete the data TulporGo keeps about you.",
    ),
    "bot.privacy.btn_export": _t("Yuklab olish (JSON)", "Скачать (JSON)", "Download (JSON)"),
    "bot.privacy.btn_delete": _t(
        "Ma'lumotlarimni o'chirish", "Удалить мои данные", "Delete my data"
    ),
    "bot.privacy.export_caption": _t(
        "TulporGo'dagi ma'lumotlaringiz.", "Ваши данные в TulporGo.", "Your data in TulporGo."
    ),
    "bot.privacy.delete_confirm": _t(
        "Ishonchingiz komilmi? Telefon, ism, mashina rasmi, hujjatlar va avto-e'lon sessiyasi o'chiriladi, ochiq so'rovlar bekor qilinadi. Qatnovlar tarixi va to'lov yozuvlari ismsiz holda qoladi. Buni qaytarib bo'lmaydi.",
        "Вы уверены? Будут удалены телефон, имя, фото автомобиля, документы и сессия автообъявлений, открытые запросы отменятся. История поездок и записи об оплатах останутся без имени. Отменить это нельзя.",
        "Are you sure? Your phone, name, car photo, documents and auto-posting session are deleted and open requests are cancelled. Trip history and payment records stay without your name. This cannot be undone.",
    ),
    "bot.privacy.btn_delete_yes": _t("Ha, o'chirilsin", "Да, удалить", "Yes, delete"),
    "bot.privacy.btn_keep": _t("Yo'q, qolsin", "Нет, оставить", "No, keep it"),
    "bot.privacy.kept": _t(
        "Hech narsa o'chirilmadi.", "Ничего не удалено.", "Nothing was deleted."
    ),
    "bot.privacy.deleted": _t(
        "Ma'lumotlaringiz o'chirildi. Qaytsangiz, /start bilan yangidan boshlaysiz.",
        "Ваши данные удалены. Если вернётесь — начнёте заново с /start.",
        "Your data has been deleted. If you come back, /start begins afresh.",
    ),
    "bot.join.declined": _t(
        "Haydovchilar guruhiga faqat ro'yxatdan o'tgan haydovchilar qabul qilinadi. Ro'yxatdan o'tish: {link}",
        "В группу водителей принимаются только зарегистрированные водители. Регистрация: {link}",
        "Only registered drivers can join the drivers group. Register here: {link}",
    ),
    "bot.err.active_trip": _t(
        "Avval joriy qatnovni yakunlang yoki bekor qiling.",
        "Сначала завершите или отмените текущую поездку.",
        "Finish or cancel your current trip first.",
    ),
    "bot.err.blocked": _t(
        "Hisobingiz bloklangan.", "Ваш аккаунт заблокирован.", "Your account is blocked."
    ),
    "bot.err.bad_document_kind": _t(
        "Hujjat turi noto'g'ri.", "Неверный тип документа.", "Wrong document type."
    ),
    "bot.err.document_not_found": _t(
        "Hujjat serverda topilmadi.",
        "Документ на сервере не найден.",
        "The document was not found on the server.",
    ),
    "bot.err.bad_file_type": _t(
        "Fayl turi mos emas. Rasm yoki PDF yuboring.",
        "Неподходящий тип файла. Отправьте фото или PDF.",
        "Unsupported file type. Send a photo or PDF.",
    ),
    "bot.err.bad_seats": _t(
        "O'rinlar soni 1 dan 8 gacha bo'lsin.", "Число мест — от 1 до 8.", "Seats must be 1 to 8."
    ),
    "bot.err.route_required": _t(
        "Yo'nalishni ko'rsating.", "Укажите маршрут.", "Please give the route."
    ),
    "bot.err.same_place": _t(
        "Ketish va borish joyi bir xil bo'lmasin.",
        "Пункты отправления и назначения совпадают.",
        "Origin and destination are the same.",
    ),
    "bot.err.depart_in_past": _t(
        "Vaqt o'tib ketgan. Boshqa vaqtni tanlang.",
        "Это время уже прошло. Выберите другое.",
        "That time has passed. Pick another.",
    ),
    "bot.err.too_many_open_requests": _t(
        "Ochiq so'rovlar ko'p. Avvalgisini bekor qiling yoki kuting: /qatnovlarim",
        "Слишком много открытых заявок. Отмените одну или подождите: /qatnovlarim",
        "Too many open requests. Cancel one or wait: /qatnovlarim",
    ),
    "bot.err.request_not_found": _t(
        "So'rov topilmadi.", "Заявка не найдена.", "Request not found."
    ),
    "bot.err.not_your_request": _t(
        "Bu sizning so'rovingiz emas.", "Это не ваша заявка.", "This is not your request."
    ),
    "bot.err.request_not_open": _t(
        "So'rov yopilgan.", "Заявка закрыта.", "This request is closed."
    ),
    "bot.err.driver_not_active": _t(
        "Haydovchi hisobingiz faol emas.",
        "Ваш водительский аккаунт неактивен.",
        "Your driver account is not active.",
    ),
    "bot.err.subscription_required": _t(
        "Taklif berish uchun obuna kerak: /obuna",
        "Для предложений нужна подписка: /obuna",
        "A subscription is needed to make offers: /obuna",
    ),
    "bot.err.own_request": _t(
        "O'z so'rovingizga taklif bera olmaysiz.",
        "Нельзя предложить цену на свою заявку.",
        "You cannot offer on your own request.",
    ),
    "bot.err.bad_price": _t(
        "Narx noto'g'ri. 1 000 dan 5 000 000 so'mgacha raqam yozing.",
        "Неверная цена. Напишите число от 1 000 до 5 000 000 сум.",
        "Invalid price. Type a number from 1 000 to 5 000 000 so'm.",
    ),
    "bot.err.not_enough_seats": _t(
        "Mashinangizda o'rin yetmaydi.",
        "В вашей машине не хватает мест.",
        "Your car does not have enough seats.",
    ),
    "bot.err.offer_closed": _t(
        "Bu taklif yopilgan.", "Это предложение закрыто.", "This offer is closed."
    ),
    "bot.err.offer_not_open": _t(
        "Taklif endi amal qilmaydi.",
        "Предложение больше не действует.",
        "The offer is no longer open.",
    ),
    "bot.err.offer_not_found": _t(
        "Taklif topilmadi.", "Предложение не найдено.", "Offer not found."
    ),
    "bot.err.counter_must_be_lower": _t(
        "Sizning narxingiz haydovchi narxidan past bo'lsin.",
        "Ваша цена должна быть ниже цены водителя.",
        "Your price must be lower than the driver's.",
    ),
    "bot.err.not_your_offer": _t(
        "Bu sizning taklifingiz emas.", "Это не ваше предложение.", "This is not your offer."
    ),
    "bot.err.no_counter": _t(
        "Narx taklifi yo'q.", "Встречной цены нет.", "There is no counter-offer."
    ),
    "bot.err.already_matched": _t(
        "So'rov allaqachon band.", "Заявка уже занята.", "The request is already matched."
    ),
    "bot.err.driver_only": _t(
        "Bu amal faqat haydovchi uchun.", "Это действие только для водителя.", "Drivers only."
    ),
    "bot.err.trip_not_confirmed": _t(
        "Qatnovni boshlab bo'lmaydi.", "Нельзя начать эту поездку.", "This trip cannot be started."
    ),
    "bot.err.trip_not_active": _t(
        "Qatnov allaqachon yakunlangan yoki bekor qilingan.",
        "Поездка уже завершена или отменена.",
        "The trip is already finished or cancelled.",
    ),
    "bot.err.trip_not_cancellable": _t(
        "Boshlangan qatnovni bekor qilib bo'lmaydi.",
        "Начатую поездку нельзя отменить.",
        "A trip that has started cannot be cancelled.",
    ),
    "bot.err.not_your_trip": _t(
        "Bu sizning qatnovingiz emas.", "Это не ваша поездка.", "This is not your trip."
    ),
    "bot.err.trip_not_found": _t("Qatnov topilmadi.", "Поездка не найдена.", "Trip not found."),
    "bot.err.trip_not_completed": _t(
        "Qatnov hali yakunlanmagan.", "Поездка ещё не завершена.", "The trip is not finished yet."
    ),
    "bot.err.bad_stars": _t("Baho 1 dan 5 gacha.", "Оценка от 1 до 5.", "Rating is 1 to 5."),
    "bot.err.already_rated": _t(
        "Siz allaqachon baholagansiz.", "Вы уже оценили.", "You have already rated."
    ),
    "bot.err.complaint_too_short": _t(
        "Shikoyat juda qisqa. Batafsilroq yozing.",
        "Жалоба слишком короткая. Опишите подробнее.",
        "The complaint is too short. Add details.",
    ),
    "bot.err.complaint_closed": _t(
        "Shikoyat allaqachon ko'rib chiqilgan.", "Жалоба уже рассмотрена.", "Already resolved."
    ),
    "bot.err.complaint_not_found": _t(
        "Shikoyat topilmadi.", "Жалоба не найдена.", "Complaint not found."
    ),
    "bot.err.phone_required": _t(
        "Avval telefon raqamingizni yuboring.",
        "Сначала отправьте номер телефона.",
        "Share your phone number first.",
    ),
    "bot.err.bad_phone": _t(
        "O'zbekiston raqami kerak (+998...).",
        "Нужен узбекский номер (+998...).",
        "An Uzbek number (+998...) is required.",
    ),
    "bot.err.already_driver": _t(
        "Siz allaqachon haydovchisiz.", "Вы уже водитель.", "You are already a driver."
    ),
    "bot.err.bad_plate": _t(
        "Davlat raqami noto'g'ri. Masalan: 30 A 123 BC",
        "Неверный госномер. Например: 30 A 123 BC",
        "Invalid plate. Example: 30 A 123 BC",
    ),
    "bot.err.plate_taken": _t(
        "Bu raqam allaqachon ro'yxatda.",
        "Этот номер уже зарегистрирован.",
        "This plate is already registered.",
    ),
    "bot.err.not_driver": _t(
        "Avval haydovchi sifatida ro'yxatdan o'ting.",
        "Сначала зарегистрируйтесь как водитель.",
        "Register as a driver first.",
    ),
    "bot.err.documents_required": _t(
        "Ikkala hujjat ham kerak.", "Нужны оба документа.", "Both documents are required."
    ),
    "bot.err.documents_missing": _t(
        "Hujjatlar to'liq emas.", "Документы неполные.", "The documents are incomplete."
    ),
    "bot.err.admin_only": _t("Ruxsat yo'q.", "Нет доступа.", "Not allowed."),
    "bot.err.already_verified": _t(
        "Haydovchi allaqachon tasdiqlangan.",
        "Водитель уже подтверждён.",
        "The driver is already verified.",
    ),
    "bot.err.driver_not_found": _t(
        "Haydovchi topilmadi.", "Водитель не найден.", "Driver not found."
    ),
    "bot.err.user_not_found": _t(
        "Foydalanuvchi topilmadi.", "Пользователь не найден.", "User not found."
    ),
    "bot.err.self_referral": _t(
        "O'z havolangiz bilan ro'yxatdan o'tib bo'lmaydi.",
        "Нельзя использовать собственную ссылку.",
        "You cannot use your own invitation link.",
    ),
    "bot.err.cannot_block_self": _t(
        "O'zingizni bloklab bo'lmaydi.", "Нельзя заблокировать себя.", "You cannot block yourself."
    ),
    # ---- optional Telegram features, all behind flags that are off by default (GOAL.md §4) ----
    "bot.topic.name": _t("🚕 {route} · {time}", "🚕 {route} · {time}", "🚕 {route} · {time}"),
    "bot.cmd.group.taksi": _t(
        "Taksi chaqirish (shaxsiy chatda)",
        "Вызвать такси (в личном чате)",
        "Order a taxi (in private chat)",
    ),
    "bot.cmd.group.yordam": _t(
        "Yordam (shaxsiy chatda)", "Помощь (в личном чате)", "Help (in private chat)"
    ),
    "bot.group.private_only": _t(
        "Taksi buyurtmasi shaxsiy chatda — guruh toza qoladi. Tugmani bosing.",
        "Заказ такси оформляется в личном чате — группа остаётся чистой. Нажмите кнопку.",
        "Taxi orders are made in a private chat, so the group stays clean. Tap the button.",
    ),
    "bot.group.btn": _t("Shaxsiy chatda ochish", "Открыть в личном чате", "Open in private chat"),
    "bot.widget.title": _t("TulporGo qatnovi", "Поездка TulporGo", "TulporGo trip"),
}
