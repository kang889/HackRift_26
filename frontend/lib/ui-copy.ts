// Patient-facing interview wording, shown in the language the patient chose.
// Draft translations, not yet reviewed by fluent speakers. Numbers stay as
// digits (0-9) in every language. The answer review/summary stays in English.
import type { Language, UiState } from "./types";

export type UiCopy = {
  status: Record<UiState, string>;
  busy: string;
  unreachable: string;
  stale: string;
  unusable: string;
  tooLarge: string;
  generic: string;
  sessionGone: string;
  resumeFailed: string;
  tooShort: string;
  stop: string;
  demo: string;
  changeLanguage: string;
  review: string;
  questionOf: (n: number, total: number) => string;
  draft: (name: string) => string;
  noWording: (name: string) => string;
  notSaved: string;
  heard: string;
  untranslated: string;
  playConfirmation: string;
  confirm: string;
  sayAgain: string;
  type: string;
  notSure: string;
  skip: string;
  decline: string;
  askParamedic: string;
  typeLabel: string;
  checkTyped: string;
  cancel: string;
  orType: string;
  placeholder: string;
  sendTyped: string;
  saved: string;
  marked: string;
  doneTitle: string;
  stoppedTitle: string;
  doneBody: string;
  stoppedBody: string;
  stopPending: string;
  stopSaved: string;
  stopFailed: string;
  retryStop: string;
  restart: string;
  hold: string;
  listening: string;
  preparing: string;
  startingMic: string;
};

const en: UiCopy = {
  status: {
    idle: "",
    detecting: "Detecting your language…",
    confirming: "Is this your language?",
    speaking: "Speaking",
    listening: "Listening",
    processing: "Working…",
    clarifying: "One more detail, please",
    retry: "Let’s try again",
    complete: "Finished",
    error: "Something went wrong",
    awaiting_answer_confirmation: "Waiting for you to check",
    correcting: "Correcting",
    manual_input: "Type your answer",
  },
  busy: "The system is busy. Wait a moment and try again.",
  unreachable:
    "The service cannot be reached. You can try again, or ask a person for help.",
  stale: "That screen was out of date. It has been refreshed.",
  unusable: "That could not be used. Say it again or type it.",
  tooLarge: "That recording was too large. Please record a shorter answer.",
  generic: "Something went wrong. Please try again or ask a person for help.",
  sessionGone:
    "Your previous session is no longer available. Start a new interview.",
  resumeFailed:
    "Your previous interview could not be loaded. Retry when connected.",
  tooShort:
    "That was too short. Tap to speak, then tap again when you’re done.",
  stop: "Stop",
  demo: "Demo: answers are simulated",
  changeLanguage: "Change language",
  review: "Review recorded answers",
  questionOf: (n, total) => `Question ${n} of ${total}`,
  draft: (name) => `Draft ${name} wording, not yet reviewed.`,
  noWording: (name) =>
    `${name} wording is not available yet. Shown in English.`,
  notSaved: "Not saved yet. Please check.",
  heard: "What was heard:",
  untranslated:
    "This confirmation could not be translated. Shown in English; please ask for help if you cannot check it.",
  playConfirmation: "▶ Play confirmation",
  confirm: "Confirm",
  sayAgain: "Say again",
  type: "Type",
  notSure: "Not sure",
  skip: "Skip",
  decline: "Decline",
  askParamedic: "Ask a paramedic about this",
  typeLabel: "Type your answer",
  checkTyped: "Check my typed answer",
  cancel: "Cancel",
  orType: "or type your answer",
  placeholder: "Type your answer here",
  sendTyped: "Send answer",
  saved: "✓ Saved: your last answer",
  marked: "Marked for the paramedic",
  doneTitle: "All done",
  stoppedTitle: "Stopped",
  doneBody: "Thank you. A paramedic still needs to check your answers.",
  stoppedBody:
    "Recording has stopped on this device. Please tell a paramedic or another person that you stopped.",
  stopPending: "Waiting for the server to acknowledge the stop…",
  stopSaved: "The server acknowledged the stop.",
  stopFailed:
    "The server has not acknowledged the stop. Its session may still be active; retry when connected.",
  retryStop: "Retry notifying server",
  restart: "Restart demo",
  hold: "Hold to talk",
  listening: "Listening… release to send",
  preparing: "Preparing recording…",
  startingMic: "Starting microphone…",
};

const zh: UiCopy = {
  status: {
    idle: "",
    detecting: "正在识别您的语言…",
    confirming: "这是您的语言吗？",
    speaking: "正在播放",
    listening: "正在聆听",
    processing: "正在处理…",
    clarifying: "请再补充一点细节",
    retry: "我们再试一次",
    complete: "已完成",
    error: "出了点问题",
    awaiting_answer_confirmation: "等待您核对",
    correcting: "正在更正",
    manual_input: "请输入您的回答",
  },
  busy: "系统繁忙，请稍候再试。",
  unreachable: "无法连接服务。您可以重试，或请身边的人帮忙。",
  stale: "该页面已过期，已为您刷新。",
  unusable: "无法使用这段内容。请再说一遍或直接输入。",
  tooLarge: "录音太大，请录一段更短的回答。",
  generic: "出了点问题。请重试，或请身边的人帮忙。",
  sessionGone: "之前的问答已无法使用。请开始新的问答。",
  resumeFailed: "无法载入之前的问答。连接后请重试。",
  tooShort: "录音太短。请点按开始说话，说完后再点按发送。",
  stop: "停止",
  demo: "演示：回答为模拟内容",
  changeLanguage: "更改语言",
  review: "查看已记录的回答",
  questionOf: (n, total) => `第 ${n} 题，共 ${total} 题`,
  draft: (name) => `${name}措辞为草稿，尚未审核。`,
  noWording: (name) => `暂无${name}措辞，以英文显示。`,
  notSaved: "尚未保存，请核对。",
  heard: "听到的内容：",
  untranslated: "此确认内容无法翻译，以英文显示。如无法核对，请向他人求助。",
  playConfirmation: "▶ 播放确认内容",
  confirm: "确认",
  sayAgain: "重新说",
  type: "输入",
  notSure: "不确定",
  skip: "跳过",
  decline: "拒绝回答",
  askParamedic: "请急救人员处理此题",
  typeLabel: "输入您的回答",
  checkTyped: "核对我输入的回答",
  cancel: "取消",
  orType: "或直接输入回答",
  placeholder: "在此输入您的回答",
  sendTyped: "发送回答",
  saved: "✓ 已保存：您的上一个回答",
  marked: "已标记，交由急救人员处理",
  doneTitle: "全部完成",
  stoppedTitle: "已停止",
  doneBody: "谢谢。急救人员仍需核对您的回答。",
  stoppedBody: "此设备已停止录音。请告诉急救人员或身边的人您已停止。",
  stopPending: "正在等待服务器确认停止…",
  stopSaved: "服务器已确认停止。",
  stopFailed: "服务器尚未确认停止，会话可能仍在进行。连接后请重试。",
  retryStop: "重试通知服务器",
  restart: "重新开始演示",
  hold: "按住说话",
  listening: "正在聆听…松开即发送",
  preparing: "正在准备录音…",
  startingMic: "正在启动麦克风…",
};

const ms: UiCopy = {
  status: {
    idle: "",
    detecting: "Mengesan bahasa anda…",
    confirming: "Adakah ini bahasa anda?",
    speaking: "Sedang bercakap",
    listening: "Sedang mendengar",
    processing: "Sedang diproses…",
    clarifying: "Satu butiran lagi, sila",
    retry: "Mari cuba lagi",
    complete: "Selesai",
    error: "Ada masalah",
    awaiting_answer_confirmation: "Menunggu semakan anda",
    correcting: "Sedang membetulkan",
    manual_input: "Taip jawapan anda",
  },
  busy: "Sistem sibuk. Tunggu sebentar dan cuba lagi.",
  unreachable:
    "Perkhidmatan tidak dapat dihubungi. Anda boleh cuba lagi, atau minta bantuan seseorang.",
  stale: "Skrin itu sudah lapuk. Ia telah dimuat semula.",
  unusable:
    "Jawapan itu tidak dapat digunakan. Sebut sekali lagi atau taipkannya.",
  tooLarge: "Rakaman terlalu besar. Sila rakam jawapan yang lebih pendek.",
  generic: "Ada masalah. Sila cuba lagi atau minta bantuan seseorang.",
  sessionGone:
    "Sesi anda sebelum ini tidak lagi tersedia. Mulakan temu bual baharu.",
  resumeFailed:
    "Temu bual anda sebelum ini tidak dapat dimuatkan. Cuba lagi apabila disambungkan.",
  tooShort:
    "Rakaman terlalu pendek. Ketik untuk bercakap, kemudian ketik sekali lagi apabila selesai.",
  stop: "Berhenti",
  demo: "Demo: jawapan disimulasikan",
  changeLanguage: "Tukar bahasa",
  review: "Semak jawapan yang direkodkan",
  questionOf: (n, total) => `Soalan ${n} daripada ${total}`,
  draft: (name) => `Teks ${name} ialah draf, belum disemak.`,
  noWording: (name) =>
    `Teks ${name} belum tersedia. Dipaparkan dalam bahasa Inggeris.`,
  notSaved: "Belum disimpan. Sila semak.",
  heard: "Yang didengar:",
  untranslated:
    "Pengesahan ini tidak dapat diterjemahkan. Dipaparkan dalam bahasa Inggeris; minta bantuan jika anda tidak dapat menyemaknya.",
  playConfirmation: "▶ Main pengesahan",
  confirm: "Sahkan",
  sayAgain: "Sebut semula",
  type: "Taip",
  notSure: "Tidak pasti",
  skip: "Langkau",
  decline: "Enggan jawab",
  askParamedic: "Tanya paramedik tentang ini",
  typeLabel: "Taip jawapan anda",
  checkTyped: "Semak jawapan yang saya taip",
  cancel: "Batal",
  orType: "atau taip jawapan anda",
  placeholder: "Taip jawapan anda di sini",
  sendTyped: "Hantar jawapan",
  saved: "✓ Disimpan: jawapan terakhir anda",
  marked: "Ditandakan untuk paramedik",
  doneTitle: "Selesai",
  stoppedTitle: "Dihentikan",
  doneBody: "Terima kasih. Paramedik masih perlu menyemak jawapan anda.",
  stoppedBody:
    "Rakaman telah dihentikan pada peranti ini. Sila beritahu paramedik atau orang lain bahawa anda telah berhenti.",
  stopPending: "Menunggu pelayan mengesahkan penghentian…",
  stopSaved: "Pelayan telah mengesahkan penghentian.",
  stopFailed:
    "Pelayan belum mengesahkan penghentian. Sesinya mungkin masih aktif; cuba lagi apabila disambungkan.",
  retryStop: "Cuba maklumkan pelayan sekali lagi",
  restart: "Mulakan semula demo",
  hold: "Tekan dan tahan untuk bercakap",
  listening: "Sedang mendengar… lepaskan untuk hantar",
  preparing: "Menyediakan rakaman…",
  startingMic: "Menghidupkan mikrofon…",
};

const ta: UiCopy = {
  status: {
    idle: "",
    detecting: "உங்கள் மொழி கண்டறியப்படுகிறது…",
    confirming: "இது உங்கள் மொழியா?",
    speaking: "பேசுகிறது",
    listening: "கேட்கிறது",
    processing: "செயலாக்குகிறது…",
    clarifying: "இன்னும் ஒரு விவரம் தேவை",
    retry: "மீண்டும் முயற்சிப்போம்",
    complete: "முடிந்தது",
    error: "ஏதோ தவறு நடந்தது",
    awaiting_answer_confirmation: "நீங்கள் சரிபார்க்கக் காத்திருக்கிறது",
    correcting: "திருத்துகிறது",
    manual_input: "உங்கள் பதிலைத் தட்டச்சு செய்யவும்",
  },
  busy: "அமைப்பு பிஸியாக உள்ளது. சிறிது நேரம் காத்திருந்து மீண்டும் முயற்சிக்கவும்.",
  unreachable:
    "சேவையை அணுக முடியவில்லை. மீண்டும் முயற்சிக்கலாம், அல்லது ஒருவரிடம் உதவி கேட்கலாம்.",
  stale: "அந்தத் திரை பழையதாகிவிட்டது. அது புதுப்பிக்கப்பட்டது.",
  unusable: "அதைப் பயன்படுத்த முடியவில்லை. மீண்டும் சொல்லவும் அல்லது தட்டச்சு செய்யவும்.",
  tooLarge: "பதிவு மிகப் பெரியது. குறுகிய பதிலைப் பதிவு செய்யவும்.",
  generic: "ஏதோ தவறு நடந்தது. மீண்டும் முயற்சிக்கவும் அல்லது ஒருவரிடம் உதவி கேட்கவும்.",
  sessionGone: "உங்கள் முந்தைய அமர்வு இனி கிடைக்காது. புதிய நேர்காணலைத் தொடங்கவும்.",
  resumeFailed:
    "உங்கள் முந்தைய நேர்காணலை ஏற்ற முடியவில்லை. இணைப்பு கிடைத்ததும் மீண்டும் முயற்சிக்கவும்.",
  tooShort: "பதிவு மிகக் குறுகியது. பேசத் தட்டவும். பேசி முடித்ததும் மீண்டும் தட்டவும்.",
  stop: "நிறுத்து",
  demo: "செயல்விளக்கம்: பதில்கள் உருவகப்படுத்தப்பட்டவை",
  changeLanguage: "மொழியை மாற்றவும்",
  review: "பதிவான பதில்களைப் பார்க்கவும்",
  questionOf: (n, total) => `கேள்வி ${n} / ${total}`,
  draft: (name) => `${name} சொற்கள் வரைவு நிலையில் உள்ளன, இன்னும் சரிபார்க்கப்படவில்லை.`,
  noWording: (name) =>
    `${name} சொற்கள் இன்னும் கிடைக்கவில்லை. ஆங்கிலத்தில் காட்டப்படுகிறது.`,
  notSaved: "இன்னும் சேமிக்கப்படவில்லை. சரிபார்க்கவும்.",
  heard: "கேட்டது:",
  untranslated:
    "இந்த உறுதிப்படுத்தலை மொழிபெயர்க்க முடியவில்லை. ஆங்கிலத்தில் காட்டப்படுகிறது; சரிபார்க்க முடியாவிட்டால் உதவி கேட்கவும்.",
  playConfirmation: "▶ உறுதிப்படுத்தலை இயக்கு",
  confirm: "உறுதிசெய்",
  sayAgain: "மீண்டும் சொல்",
  type: "தட்டச்சு செய்",
  notSure: "தெரியவில்லை",
  skip: "தவிர்",
  decline: "பதிலளிக்க மறு",
  askParamedic: "இதைப் பற்றி மருத்துவ உதவியாளரிடம் கேளுங்கள்",
  typeLabel: "உங்கள் பதிலைத் தட்டச்சு செய்யவும்",
  checkTyped: "நான் தட்டச்சு செய்த பதிலைச் சரிபார்",
  cancel: "ரத்து செய்",
  orType: "அல்லது பதிலைத் தட்டச்சு செய்யவும்",
  placeholder: "உங்கள் பதிலை இங்கே தட்டச்சு செய்யவும்",
  sendTyped: "பதிலை அனுப்பு",
  saved: "✓ சேமிக்கப்பட்டது: உங்கள் கடைசி பதில்",
  marked: "மருத்துவ உதவியாளருக்காகக் குறிக்கப்பட்டது",
  doneTitle: "எல்லாம் முடிந்தது",
  stoppedTitle: "நிறுத்தப்பட்டது",
  doneBody: "நன்றி. மருத்துவ உதவியாளர் உங்கள் பதில்களை இன்னும் சரிபார்க்க வேண்டும்.",
  stoppedBody:
    "இந்தச் சாதனத்தில் பதிவு நிறுத்தப்பட்டது. நீங்கள் நிறுத்தியதை மருத்துவ உதவியாளரிடம் அல்லது வேறொருவரிடம் சொல்லுங்கள்.",
  stopPending: "நிறுத்தத்தைச் சேவையகம் உறுதிப்படுத்தக் காத்திருக்கிறது…",
  stopSaved: "சேவையகம் நிறுத்தத்தை உறுதிப்படுத்தியது.",
  stopFailed:
    "சேவையகம் இன்னும் நிறுத்தத்தை உறுதிப்படுத்தவில்லை. அமர்வு இன்னும் செயலில் இருக்கலாம்; இணைப்பு கிடைத்ததும் மீண்டும் முயற்சிக்கவும்.",
  retryStop: "சேவையகத்திற்கு மீண்டும் தெரிவி",
  restart: "செயல்விளக்கத்தை மீண்டும் தொடங்கு",
  hold: "பேச அழுத்திப் பிடிக்கவும்",
  listening: "கேட்கிறது… அனுப்ப விடுவிக்கவும்",
  preparing: "பதிவு தயாராகிறது…",
  startingMic: "ஒலிவாங்கி தொடங்குகிறது…",
};

const bn: UiCopy = {
  status: {
    idle: "",
    detecting: "আপনার ভাষা শনাক্ত করা হচ্ছে…",
    confirming: "এটি কি আপনার ভাষা?",
    speaking: "বলা হচ্ছে",
    listening: "শোনা হচ্ছে",
    processing: "কাজ চলছে…",
    clarifying: "আর একটি তথ্য দিন",
    retry: "চলুন আবার চেষ্টা করি",
    complete: "শেষ হয়েছে",
    error: "কিছু একটা সমস্যা হয়েছে",
    awaiting_answer_confirmation: "আপনার যাচাইয়ের অপেক্ষা",
    correcting: "সংশোধন করা হচ্ছে",
    manual_input: "আপনার উত্তর টাইপ করুন",
  },
  busy: "সিস্টেম ব্যস্ত। একটু অপেক্ষা করে আবার চেষ্টা করুন।",
  unreachable:
    "সেবার সাথে সংযোগ করা যাচ্ছে না। আবার চেষ্টা করতে পারেন, অথবা কারও সাহায্য নিন।",
  stale: "ওই পর্দাটি পুরোনো হয়ে গিয়েছিল। এটি রিফ্রেশ করা হয়েছে।",
  unusable: "এটি ব্যবহার করা যায়নি। আবার বলুন বা টাইপ করুন।",
  tooLarge: "রেকর্ডিংটি খুব বড়। ছোট উত্তর রেকর্ড করুন।",
  generic: "কিছু একটা সমস্যা হয়েছে। আবার চেষ্টা করুন বা কারও সাহায্য নিন।",
  sessionGone: "আপনার আগের সেশনটি আর পাওয়া যাচ্ছে না। নতুন সাক্ষাৎকার শুরু করুন।",
  resumeFailed:
    "আপনার আগের সাক্ষাৎকারটি লোড করা যায়নি। সংযোগ পেলে আবার চেষ্টা করুন।",
  tooShort: "রেকর্ডিংটি খুব ছোট। বলতে ট্যাপ করুন, তারপর বলা শেষ হলে আবার ট্যাপ করুন।",
  stop: "থামান",
  demo: "ডেমো: উত্তরগুলো কৃত্রিম",
  changeLanguage: "ভাষা বদলান",
  review: "রেকর্ড করা উত্তর দেখুন",
  questionOf: (n, total) => `প্রশ্ন ${n} / ${total}`,
  draft: (name) => `${name} ভাষার লেখাটি খসড়া, এখনও যাচাই হয়নি।`,
  noWording: (name) => `${name} ভাষার লেখা এখনও নেই। ইংরেজিতে দেখানো হচ্ছে।`,
  notSaved: "এখনও সংরক্ষিত হয়নি। যাচাই করুন।",
  heard: "যা শোনা গেছে:",
  untranslated:
    "এই নিশ্চিতকরণটি অনুবাদ করা যায়নি। ইংরেজিতে দেখানো হচ্ছে; যাচাই করতে না পারলে সাহায্য নিন।",
  playConfirmation: "▶ নিশ্চিতকরণ শুনুন",
  confirm: "নিশ্চিত করুন",
  sayAgain: "আবার বলুন",
  type: "টাইপ করুন",
  notSure: "নিশ্চিত নই",
  skip: "এড়িয়ে যান",
  decline: "উত্তর দেব না",
  askParamedic: "এ বিষয়ে প্যারামেডিককে জিজ্ঞাসা করুন",
  typeLabel: "আপনার উত্তর টাইপ করুন",
  checkTyped: "আমার টাইপ করা উত্তর যাচাই করুন",
  cancel: "বাতিল",
  orType: "অথবা উত্তর টাইপ করুন",
  placeholder: "আপনার উত্তর এখানে লিখুন",
  sendTyped: "উত্তর পাঠান",
  saved: "✓ সংরক্ষিত: আপনার শেষ উত্তর",
  marked: "প্যারামেডিকের জন্য চিহ্নিত",
  doneTitle: "সব শেষ",
  stoppedTitle: "থামানো হয়েছে",
  doneBody: "ধন্যবাদ। একজন প্যারামেডিককে এখনও আপনার উত্তরগুলো যাচাই করতে হবে।",
  stoppedBody:
    "এই ডিভাইসে রেকর্ডিং বন্ধ হয়েছে। আপনি থেমেছেন তা একজন প্যারামেডিক বা অন্য কাউকে জানান।",
  stopPending: "সার্ভার থামানো নিশ্চিত করার অপেক্ষায়…",
  stopSaved: "সার্ভার থামানো নিশ্চিত করেছে।",
  stopFailed:
    "সার্ভার এখনও থামানো নিশ্চিত করেনি। সেশনটি হয়তো এখনও চালু; সংযোগ পেলে আবার চেষ্টা করুন।",
  retryStop: "সার্ভারকে আবার জানানোর চেষ্টা করুন",
  restart: "ডেমো আবার শুরু করুন",
  hold: "কথা বলতে চেপে ধরুন",
  listening: "শোনা হচ্ছে… পাঠাতে ছেড়ে দিন",
  preparing: "রেকর্ডিং প্রস্তুত হচ্ছে…",
  startingMic: "মাইক্রোফোন চালু হচ্ছে…",
};

const tl: UiCopy = {
  status: {
    idle: "",
    detecting: "Tinutukoy ang iyong wika…",
    confirming: "Ito ba ang wika mo?",
    speaking: "Nagsasalita",
    listening: "Nakikinig",
    processing: "Pinoproseso…",
    clarifying: "Isa pang detalye, pakiusap",
    retry: "Subukan natin ulit",
    complete: "Tapos na",
    error: "Nagkaproblema",
    awaiting_answer_confirmation: "Hinihintay kang magsuri",
    correcting: "Itinatama",
    manual_input: "I-type ang sagot mo",
  },
  busy: "Abala ang system. Maghintay sandali at subukan ulit.",
  unreachable:
    "Hindi maabot ang serbisyo. Puwede mong subukan ulit, o humingi ng tulong sa isang tao.",
  stale: "Luma na ang screen na iyon. Na-refresh na ito.",
  unusable: "Hindi magamit iyon. Sabihin ulit o i-type ito.",
  tooLarge: "Masyadong malaki ang recording. Mag-record ng mas maikling sagot.",
  generic: "Nagkaproblema. Subukan ulit o humingi ng tulong sa isang tao.",
  sessionGone:
    "Hindi na available ang dati mong session. Magsimula ng bagong interview.",
  resumeFailed:
    "Hindi ma-load ang dati mong interview. Subukan ulit kapag may koneksyon.",
  tooShort:
    "Masyadong maikli iyon. I-tap para magsalita at i-tap ulit kapag tapos na.",
  stop: "Ihinto",
  demo: "Demo: kunwari lang ang mga sagot",
  changeLanguage: "Palitan ang wika",
  review: "Suriin ang mga naitalang sagot",
  questionOf: (n, total) => `Tanong ${n} sa ${total}`,
  draft: (name) => `Draft ang salin sa ${name}, hindi pa nasusuri.`,
  noWording: (name) => `Wala pang salin sa ${name}. Ipinapakita sa English.`,
  notSaved: "Hindi pa naka-save. Pakisuri.",
  heard: "Ang narinig:",
  untranslated:
    "Hindi maisalin ang kumpirmasyong ito. Ipinapakita sa English; humingi ng tulong kung hindi mo ito masuri.",
  playConfirmation: "▶ I-play ang kumpirmasyon",
  confirm: "Kumpirmahin",
  sayAgain: "Sabihin ulit",
  type: "I-type",
  notSure: "Hindi sigurado",
  skip: "Laktawan",
  decline: "Ayaw sumagot",
  askParamedic: "Itanong ito sa paramedic",
  typeLabel: "I-type ang sagot mo",
  checkTyped: "Suriin ang na-type kong sagot",
  cancel: "Kanselahin",
  orType: "o i-type ang sagot mo",
  placeholder: "I-type dito ang sagot mo",
  sendTyped: "Ipadala ang sagot",
  saved: "✓ Na-save: ang huli mong sagot",
  marked: "Minarkahan para sa paramedic",
  doneTitle: "Tapos na lahat",
  stoppedTitle: "Inihinto",
  doneBody: "Salamat. Kailangan pang suriin ng paramedic ang mga sagot mo.",
  stoppedBody:
    "Huminto na ang pag-record sa device na ito. Pakisabi sa paramedic o sa ibang tao na huminto ka.",
  stopPending: "Hinihintay ang server na kumpirmahin ang paghinto…",
  stopSaved: "Nakumpirma ng server ang paghinto.",
  stopFailed:
    "Hindi pa nakumpirma ng server ang paghinto. Maaaring aktibo pa ang session; subukan ulit kapag may koneksyon.",
  retryStop: "Subukang abisuhan ulit ang server",
  restart: "I-restart ang demo",
  hold: "Pindutin nang matagal para magsalita",
  listening: "Nakikinig… bitawan para ipadala",
  preparing: "Inihahanda ang recording…",
  startingMic: "Binubuksan ang mikropono…",
};

const id: UiCopy = {
  status: {
    idle: "",
    detecting: "Mendeteksi bahasa Anda…",
    confirming: "Apakah ini bahasa Anda?",
    speaking: "Sedang berbicara",
    listening: "Mendengarkan",
    processing: "Memproses…",
    clarifying: "Mohon satu detail lagi",
    retry: "Mari coba lagi",
    complete: "Selesai",
    error: "Terjadi masalah",
    awaiting_answer_confirmation: "Menunggu Anda memeriksa",
    correcting: "Mengoreksi",
    manual_input: "Ketik jawaban Anda",
  },
  busy: "Sistem sedang sibuk. Tunggu sebentar lalu coba lagi.",
  unreachable:
    "Layanan tidak dapat dihubungi. Anda bisa mencoba lagi, atau minta bantuan seseorang.",
  stale: "Layar itu sudah tidak terbaru. Layar telah dimuat ulang.",
  unusable: "Jawaban itu tidak dapat digunakan. Ucapkan lagi atau ketik.",
  tooLarge: "Rekaman terlalu besar. Silakan rekam jawaban yang lebih singkat.",
  generic: "Terjadi masalah. Silakan coba lagi atau minta bantuan seseorang.",
  sessionGone:
    "Sesi Anda sebelumnya tidak tersedia lagi. Mulai wawancara baru.",
  resumeFailed:
    "Wawancara Anda sebelumnya tidak dapat dimuat. Coba lagi saat terhubung.",
  tooShort:
    "Rekaman terlalu singkat. Ketuk untuk bicara, lalu ketuk lagi setelah selesai.",
  stop: "Berhenti",
  demo: "Demo: jawaban disimulasikan",
  changeLanguage: "Ganti bahasa",
  review: "Tinjau jawaban yang direkam",
  questionOf: (n, total) => `Pertanyaan ${n} dari ${total}`,
  draft: (name) => `Teks ${name} masih draf, belum ditinjau.`,
  noWording: (name) =>
    `Teks ${name} belum tersedia. Ditampilkan dalam bahasa Inggris.`,
  notSaved: "Belum disimpan. Silakan periksa.",
  heard: "Yang terdengar:",
  untranslated:
    "Konfirmasi ini tidak dapat diterjemahkan. Ditampilkan dalam bahasa Inggris; minta bantuan jika Anda tidak dapat memeriksanya.",
  playConfirmation: "▶ Putar konfirmasi",
  confirm: "Konfirmasi",
  sayAgain: "Ucapkan lagi",
  type: "Ketik",
  notSure: "Tidak yakin",
  skip: "Lewati",
  decline: "Tolak menjawab",
  askParamedic: "Tanyakan ini kepada paramedis",
  typeLabel: "Ketik jawaban Anda",
  checkTyped: "Periksa jawaban yang saya ketik",
  cancel: "Batal",
  orType: "atau ketik jawaban Anda",
  placeholder: "Ketik jawaban Anda di sini",
  sendTyped: "Kirim jawaban",
  saved: "✓ Tersimpan: jawaban terakhir Anda",
  marked: "Ditandai untuk paramedis",
  doneTitle: "Selesai",
  stoppedTitle: "Dihentikan",
  doneBody: "Terima kasih. Paramedis masih perlu memeriksa jawaban Anda.",
  stoppedBody:
    "Perekaman telah dihentikan di perangkat ini. Beri tahu paramedis atau orang lain bahwa Anda telah berhenti.",
  stopPending: "Menunggu server mengonfirmasi penghentian…",
  stopSaved: "Server telah mengonfirmasi penghentian.",
  stopFailed:
    "Server belum mengonfirmasi penghentian. Sesi mungkin masih aktif; coba lagi saat terhubung.",
  retryStop: "Coba beri tahu server lagi",
  restart: "Mulai ulang demo",
  hold: "Tekan dan tahan untuk berbicara",
  listening: "Mendengarkan… lepaskan untuk mengirim",
  preparing: "Menyiapkan rekaman…",
  startingMic: "Menyalakan mikrofon…",
};

const copies: Record<Language, UiCopy> = { en, zh, ms, ta, bn, tl, id };

/** Input: chosen language | Action: pick its interview wording | Output: UiCopy. */
export const uiCopy = (language: Language): UiCopy => copies[language];

/** Input: HTTP status, wording | Action: map to a patient message | Output: text. */
export function explainFailure(status: number, copy: UiCopy) {
  if (status === 429) return copy.busy;
  if (status === 503 || status === 0) return copy.unreachable;
  if (status === 409) return copy.stale;
  if (status === 422) return copy.unusable;
  if (status === 413) return copy.tooLarge;
  return copy.generic;
}
