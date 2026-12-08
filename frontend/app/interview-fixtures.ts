// Draft UI fixtures only. R1/R5 must review IDs, wording and API contracts.
export type Language = "en" | "zh" | "ms" | "ta";
export type Screen =
  | "welcome"
  | "language"
  | "confirming"
  | "interview"
  | "complete"
  | "stopped"
  | "error";
export const languages: { code: Language; label: string }[] = [
  { code: "en", label: "English" },
  { code: "zh", label: "中文" },
  { code: "ms", label: "Bahasa Melayu" },
  { code: "ta", label: "தமிழ்" },
];
type Question = {
  id: string;
  text: Record<Language, string>;
  answer: Record<Language, string>;
};
export const questions: Question[] = [
  {
    id: "chief_complaint",
    text: {
      en: "What is bothering you the most?",
      zh: "您现在最不舒服的是什么？",
      ms: "Apakah yang paling mengganggu anda sekarang?",
      ta: "இப்போது உங்களுக்கு மிகவும் தொந்தரவாக இருப்பது என்ன?",
    },
    answer: {
      en: "My stomach hurts.",
      zh: "我肚子痛。",
      ms: "Perut saya sakit.",
      ta: "எனக்கு வயிறு வலிக்கிறது.",
    },
  },
  {
    id: "onset",
    text: {
      en: "When did this start?",
      zh: "这是什么时候开始的？",
      ms: "Bilakah ini bermula?",
      ta: "இது எப்போது தொடங்கியது?",
    },
    answer: {
      en: "This morning.",
      zh: "今天早上。",
      ms: "Pagi ini.",
      ta: "இன்று காலை.",
    },
  },
  {
    id: "allergies",
    text: {
      en: "Are you aware of any allergies?",
      zh: "您知道自己有什么过敏吗？",
      ms: "Adakah anda tahu jika anda mempunyai sebarang alahan?",
      ta: "உங்களுக்கு ஏதேனும் ஒவ்வாமை இருப்பது தெரியுமா?",
    },
    answer: {
      en: "I don't know.",
      zh: "我不知道。",
      ms: "Saya tidak tahu.",
      ta: "எனக்குத் தெரியாது.",
    },
  },
];
export const copy = {
  en: {
    confirm: "Use English for this demo?",
    yes: "Confirm language",
    change: "Choose another language",
    next: "Use sample answer",
    start: "Simulate recording",
    end: "End simulation",
    idle: "Microphone off. Choose a sample answer to continue.",
    listening: "Simulated recording only — microphone is off.",
    stop: "Stop and seek human help",
    complete: "Demo complete",
    done: "You finished the sample interview. Local recordings were discarded. No responses were uploaded or sent to a paramedic.",
    stopped: "Interview stopped",
    help: "Ask a paramedic or someone nearby for help. This demo has not contacted anyone or saved any responses.",
    error: "Demo connection error",
    failed:
      "This is a simulated error. Your current question has not advanced. Retry to return to it.",
    retry: "Retry this question",
    restart: "Start again",
    progress: "Sample answers completed",
    sample: "Fictional sample answer",
    simulate: "Simulate an error",
    question: "Question",
  },
  zh: {
    confirm: "使用中文进行此演示吗？",
    yes: "确认语言",
    change: "选择其他语言",
    next: "使用示例答案",
    start: "模拟录音",
    end: "结束模拟",
    idle: "麦克风已关闭。请选择示例答案继续。",
    listening: "仅模拟录音，麦克风已关闭。",
    stop: "停止并寻求他人帮助",
    complete: "演示完成",
    done: "您已完成示例问答。本地录音已删除，没有上传答案或向医护人员发送信息。",
    stopped: "问答已停止",
    help: "请向医护人员或身边的人求助。此演示没有联系任何人或保存答案。",
    error: "演示连接错误",
    failed: "这是模拟错误。当前问题没有改变，请重试。",
    retry: "重试此问题",
    restart: "重新开始",
    progress: "已完成的示例答案",
    sample: "虚构示例答案",
    simulate: "模拟错误",
    question: "问题",
  },
  ms: {
    confirm: "Gunakan Bahasa Melayu untuk demo ini?",
    yes: "Sahkan bahasa",
    change: "Pilih bahasa lain",
    next: "Gunakan jawapan contoh",
    start: "Simulasikan rakaman",
    end: "Tamatkan simulasi",
    idle: "Mikrofon dimatikan. Pilih jawapan contoh untuk meneruskan.",
    listening: "Simulasi rakaman sahaja — mikrofon dimatikan.",
    stop: "Berhenti dan minta bantuan",
    complete: "Demo selesai",
    done: "Anda telah melengkapkan temu bual contoh. Rakaman tempatan telah dibuang. Tiada jawapan dimuat naik atau dihantar kepada paramedik.",
    stopped: "Temu bual dihentikan",
    help: "Minta bantuan paramedik atau orang berdekatan. Demo ini tidak menghubungi sesiapa atau menyimpan jawapan.",
    error: "Ralat sambungan demo",
    failed:
      "Ini ralat simulasi. Soalan semasa tidak berubah. Cuba semula untuk kembali kepadanya.",
    retry: "Cuba semula soalan ini",
    restart: "Mula semula",
    progress: "Jawapan contoh selesai",
    sample: "Jawapan contoh rekaan",
    simulate: "Simulasikan ralat",
    question: "Soalan",
  },
  ta: {
    confirm: "இந்தச் செயல்விளக்கத்திற்குத் தமிழைப் பயன்படுத்தவா?",
    yes: "மொழியை உறுதிப்படுத்து",
    change: "வேறு மொழியைத் தேர்ந்தெடு",
    next: "மாதிரி பதிலைப் பயன்படுத்து",
    start: "பதிவு செய்வதை உருவகப்படுத்து",
    end: "உருவகப்படுத்தலை நிறுத்து",
    idle: "ஒலிவாங்கி அணைக்கப்பட்டுள்ளது. தொடர மாதிரி பதிலைத் தேர்ந்தெடுக்கவும்.",
    listening:
      "இது பதிவு செய்வது போன்ற உருவகப்படுத்தல் மட்டுமே. ஒலிவாங்கி அணைக்கப்பட்டுள்ளது.",
    stop: "நிறுத்தி உதவி கேளுங்கள்",
    complete: "செயல்விளக்கம் முடிந்தது",
    done: "மாதிரி நேர்காணலை முடித்துவிட்டீர்கள். உள்ளூர் பதிவுகள் நீக்கப்பட்டன. பதில்கள் பதிவேற்றப்படவோ மருத்துவ உதவியாளருக்கு அனுப்பப்படவோ இல்லை.",
    stopped: "நேர்காணல் நிறுத்தப்பட்டது",
    help: "மருத்துவ உதவியாளரிடம் அல்லது அருகிலுள்ளவரிடம் உதவி கேளுங்கள். இந்தச் செயல்விளக்கம் யாரையும் தொடர்புகொள்ளவில்லை, பதில்களைச் சேமிக்கவில்லை.",
    error: "செயல்விளக்க இணைப்புப் பிழை",
    failed:
      "இது உருவகப்படுத்தப்பட்ட பிழை. தற்போதைய கேள்வி மாறவில்லை. மீண்டும் முயற்சிக்கவும்.",
    retry: "இந்தக் கேள்வியை மீண்டும் முயற்சி செய்",
    restart: "மீண்டும் தொடங்கு",
    progress: "முடிக்கப்பட்ட மாதிரி பதில்கள்",
    sample: "கற்பனை மாதிரி பதில்",
    simulate: "பிழையை உருவகப்படுத்து",
    question: "கேள்வி",
  },
} satisfies Record<Language, Record<string, string>>;
