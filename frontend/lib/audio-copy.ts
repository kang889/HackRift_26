// Draft translations by Fuzzook (origin/R3). Not yet reviewed by fluent speakers.
import type { Language } from "./types";

const en = {
  title: "Try your microphone",
  notice:
    "Audio stays in this tab until you leave the question. Maximum 20 seconds / 3 MB.",
  idle: "Microphone off. Use fictional information only.",
  cleared: "Recording cleared. Microphone off.",
  requesting: "Allow microphone access in your browser, or cancel below.",
  recording: "Recording. Stops automatically after 20 seconds.",
  ready: "Microphone off. Listen below. Nothing has been uploaded.",
  unsupported: "Use a supported browser on HTTPS or localhost.",
  format: "WebM or MP4 recording is unavailable. Try another browser.",
  oversized: "Recording exceeded 3 MB and was discarded. Try a shorter answer.",
  empty: "No audio was captured. Please try again.",
  failed: "Recording failed. Check your microphone and retry.",
  denied:
    "Microphone permission denied. Allow access in site settings and retry.",
  missing: "No microphone found. Connect one and retry.",
  busy: "Microphone unavailable. Close other apps using it and retry.",
  playbackError: "Playback failed. Record again or try another browser.",
  start: "Start recording",
  stop: "Stop recording",
  again: "Record again",
  discard: "Cancel / discard",
  preview: "Your recording",
  local: "Local preview only",
  timer: "Recording time",
  seconds: "seconds",
  prompt: "Sample audio playback",
  sampleNotice:
    "This test sound is not a spoken question. Reviewed question audio will be connected later.",
  play: "Play / replay test sound",
  stopAudio: "Stop audio",
  playing: "Playing test sound. Recording is disabled.",
  loading: "Loading audio…",
  fallback: "Primary audio failed. Playing the fallback test sound.",
  audioFailed:
    "Audio could not play. Try replay, or continue using the visible question.",
  finished: "Playback finished. You can record now.",
  testFailure: "Simulate primary audio failure",
  demo: "Demo controls",
  waiting: "Stop recording before playing a prompt.",
};
type AudioCopy = { [Key in keyof typeof en]: string };
// bn/tl/id cover only the keys the connected interview shows; others use English.
const drafts: Partial<Record<Language, Partial<AudioCopy>>> = {
  en,
  zh: {
    title: "试用麦克风",
    notice: "音频仅暂存在此标签页，离开问题后删除。最多20秒／3 MB。",
    idle: "麦克风已关闭。请仅使用虚构信息。",
    cleared: "录音已清除，麦克风已关闭。",
    requesting: "请允许浏览器使用麦克风，或在下方取消。",
    recording: "正在录音，20秒后自动停止。",
    ready: "麦克风已关闭。可在下方播放，未上传任何内容。",
    unsupported: "请在HTTPS或localhost上使用支持录音的浏览器。",
    format: "无法录制WebM或MP4，请尝试其他浏览器。",
    oversized: "录音超过3 MB，已删除。请录制更短的回答。",
    empty: "未录到音频，请重试。",
    failed: "录音失败，请检查麦克风后重试。",
    denied: "麦克风权限被拒绝，请在网站设置中允许访问后重试。",
    missing: "未找到麦克风，请连接后重试。",
    busy: "麦克风不可用，请关闭正在使用它的其他应用后重试。",
    playbackError: "播放失败，请重新录音或换用其他浏览器。",
    start: "开始录音",
    stop: "停止录音",
    again: "重新录音",
    discard: "取消／删除",
    preview: "您的录音",
    local: "仅本地预览",
    timer: "录音时间",
    seconds: "秒",
    prompt: "示例音频播放",
    sampleNotice: "这是测试提示音，不是问题语音。审核后的问题音频将稍后接入。",
    play: "播放／重播测试音",
    stopAudio: "停止播放",
    playing: "正在播放测试音，录音已禁用。",
    loading: "正在加载音频…",
    fallback: "主要音频失败，正在播放备用测试音。",
    audioFailed: "无法播放音频。请重播，或阅读屏幕上的问题继续。",
    finished: "播放结束，可以录音。",
    testFailure: "模拟主要音频失败",
    demo: "演示控制",
    waiting: "请先停止录音再播放提示音。",
  },
  ms: {
    title: "Cuba mikrofon anda",
    notice:
      "Audio kekal dalam tab ini sehingga anda meninggalkan soalan. Maksimum 20 saat / 3 MB.",
    idle: "Mikrofon dimatikan. Gunakan maklumat rekaan sahaja.",
    cleared: "Rakaman dipadam. Mikrofon dimatikan.",
    requesting:
      "Benarkan akses mikrofon dalam pelayar, atau batalkan di bawah.",
    recording: "Sedang merakam. Berhenti secara automatik selepas 20 saat.",
    ready: "Mikrofon dimatikan. Dengar di bawah. Tiada muat naik.",
    unsupported: "Gunakan pelayar yang disokong melalui HTTPS atau localhost.",
    format: "Rakaman WebM atau MP4 tidak tersedia. Cuba pelayar lain.",
    oversized: "Rakaman melebihi 3 MB dan dibuang. Cuba jawapan lebih pendek.",
    empty: "Tiada audio dirakam. Cuba semula.",
    failed: "Rakaman gagal. Periksa mikrofon dan cuba semula.",
    denied:
      "Kebenaran mikrofon ditolak. Benarkan akses dalam tetapan laman dan cuba semula.",
    missing: "Tiada mikrofon ditemui. Sambungkan mikrofon dan cuba semula.",
    busy: "Mikrofon tidak tersedia. Tutup aplikasi lain yang menggunakannya.",
    playbackError: "Main balik gagal. Rakam semula atau cuba pelayar lain.",
    start: "Mula merakam",
    stop: "Hentikan rakaman",
    again: "Rakam semula",
    discard: "Batal / padam",
    preview: "Rakaman anda",
    local: "Pratonton setempat sahaja",
    timer: "Masa rakaman",
    seconds: "saat",
    prompt: "Main balik audio contoh",
    sampleNotice:
      "Bunyi ujian ini bukan soalan yang dituturkan. Audio soalan yang disemak akan disambungkan kemudian.",
    play: "Main / ulang bunyi ujian",
    stopAudio: "Hentikan audio",
    playing: "Bunyi ujian dimainkan. Rakaman dinyahdayakan.",
    loading: "Memuatkan audio…",
    fallback: "Audio utama gagal. Bunyi ujian sandaran dimainkan.",
    audioFailed:
      "Audio tidak dapat dimainkan. Cuba semula atau teruskan dengan soalan pada skrin.",
    finished: "Main balik tamat. Anda boleh merakam sekarang.",
    testFailure: "Simulasikan kegagalan audio utama",
    demo: "Kawalan demo",
    waiting: "Hentikan rakaman sebelum memainkan soalan.",
  },
  ta: {
    title: "ஒலிவாங்கியைச் சோதிக்கவும்",
    notice:
      "கேள்வியை விட்டு வெளியேறும் வரை ஒலி இந்தத் தாவலில் இருக்கும். அதிகபட்சம் 20 வினாடிகள் / 3 MB.",
    idle: "ஒலிவாங்கி அணைக்கப்பட்டுள்ளது. கற்பனைத் தகவலை மட்டும் பயன்படுத்தவும்.",
    cleared: "பதிவு நீக்கப்பட்டது. ஒலிவாங்கி அணைக்கப்பட்டுள்ளது.",
    requesting: "உலாவியில் ஒலிவாங்கி அனுமதி வழங்கவும் அல்லது கீழே ரத்து செய்யவும்.",
    recording: "பதிவு நடைபெறுகிறது. 20 வினாடிகளில் தானாக நிறுத்தப்படும்.",
    ready: "ஒலிவாங்கி அணைக்கப்பட்டுள்ளது. கீழே கேட்கலாம். எதுவும் பதிவேற்றப்படவில்லை.",
    unsupported: "HTTPS அல்லது localhost மூலம் ஆதரிக்கப்படும் உலாவியைப் பயன்படுத்தவும்.",
    format: "WebM அல்லது MP4 பதிவு கிடைக்கவில்லை. வேறு உலாவியை முயற்சிக்கவும்.",
    oversized:
      "பதிவு 3 MB-ஐத் தாண்டியதால் நீக்கப்பட்டது. குறுகிய பதிலைப் பதிவு செய்யவும்.",
    empty: "ஒலி பதிவு செய்யப்படவில்லை. மீண்டும் முயற்சிக்கவும்.",
    failed: "பதிவு தோல்வியடைந்தது. ஒலிவாங்கியைச் சரிபார்க்கவும்.",
    denied:
      "ஒலிவாங்கி அனுமதி மறுக்கப்பட்டது. தள அமைப்புகளில் அனுமதித்து மீண்டும் முயற்சிக்கவும்.",
    missing: "ஒலிவாங்கி இல்லை. ஒன்றை இணைத்து மீண்டும் முயற்சிக்கவும்.",
    busy: "ஒலிவாங்கி கிடைக்கவில்லை. அதைப் பயன்படுத்தும் பிற செயலிகளை மூடவும்.",
    playbackError:
      "ஒலியை இயக்க முடியவில்லை. மீண்டும் பதிவு செய்யவும் அல்லது வேறு உலாவியை முயற்சிக்கவும்.",
    start: "பதிவைத் தொடங்கு",
    stop: "பதிவை நிறுத்து",
    again: "மீண்டும் பதிவு செய்",
    discard: "ரத்து / நீக்கு",
    preview: "உங்கள் பதிவு",
    local: "உள்ளூர் முன்னோட்டம் மட்டும்",
    timer: "பதிவு நேரம்",
    seconds: "வினாடிகள்",
    prompt: "மாதிரி ஒலியை இயக்கு",
    sampleNotice:
      "இது சோதனை ஒலி மட்டுமே, பேசப்படும் கேள்வி அல்ல. சரிபார்க்கப்பட்ட கேள்வி ஒலி பின்னர் இணைக்கப்படும்.",
    play: "சோதனை ஒலியை இயக்கு / மீண்டும் இயக்கு",
    stopAudio: "ஒலியை நிறுத்து",
    playing: "சோதனை ஒலி இயங்குகிறது. பதிவு முடக்கப்பட்டுள்ளது.",
    loading: "ஒலி ஏற்றப்படுகிறது…",
    fallback: "முதன்மை ஒலி தோல்வியடைந்தது. மாற்றுச் சோதனை ஒலி இயங்குகிறது.",
    audioFailed:
      "ஒலியை இயக்க முடியவில்லை. மீண்டும் முயற்சிக்கவும் அல்லது திரையிலுள்ள கேள்வியுடன் தொடரவும்.",
    finished: "ஒலி முடிந்தது. இப்போது பதிவு செய்யலாம்.",
    testFailure: "முதன்மை ஒலி தோல்வியை உருவகப்படுத்து",
    demo: "செயல்விளக்கக் கட்டுப்பாடுகள்",
    waiting: "ஒலியை இயக்குவதற்கு முன் பதிவை நிறுத்தவும்.",
  },
  bn: {
    unsupported: "HTTPS বা localhost-এ সমর্থিত একটি ব্রাউজার ব্যবহার করুন।",
    oversized: "রেকর্ডিং 3 MB ছাড়িয়েছে, তাই মুছে ফেলা হয়েছে। ছোট উত্তর দিন।",
    empty: "কোনো শব্দ রেকর্ড হয়নি। আবার চেষ্টা করুন।",
    failed: "রেকর্ডিং ব্যর্থ হয়েছে। মাইক্রোফোন দেখে আবার চেষ্টা করুন।",
    denied:
      "মাইক্রোফোনের অনুমতি দেওয়া হয়নি। সাইট সেটিংসে অনুমতি দিয়ে আবার চেষ্টা করুন।",
    missing: "কোনো মাইক্রোফোন পাওয়া যায়নি। একটি সংযুক্ত করে আবার চেষ্টা করুন।",
    busy: "মাইক্রোফোন পাওয়া যাচ্ছে না। এটি ব্যবহারকারী অন্য অ্যাপ বন্ধ করে আবার চেষ্টা করুন।",
    sampleNotice:
      "এটি একটি পরীক্ষামূলক শব্দ, বলা প্রশ্ন নয়। যাচাই করা প্রশ্নের অডিও পরে যুক্ত হবে।",
    stopAudio: "অডিও থামান",
    loading: "অডিও লোড হচ্ছে…",
    audioFailed:
      "অডিও চালানো যায়নি। আবার চালান, অথবা পর্দার প্রশ্ন দেখে এগিয়ে যান।",
  },
  tl: {
    unsupported: "Gumamit ng suportadong browser sa HTTPS o localhost.",
    oversized:
      "Lumampas sa 3 MB ang recording kaya tinanggal. Subukan ang mas maikling sagot.",
    empty: "Walang nakuhang audio. Pakisubukan ulit.",
    failed: "Nabigo ang pag-record. Suriin ang mikropono at subukan ulit.",
    denied:
      "Tinanggihan ang pahintulot sa mikropono. Payagan ito sa site settings at subukan ulit.",
    missing: "Walang nakitang mikropono. Magkabit ng isa at subukan ulit.",
    busy: "Hindi magamit ang mikropono. Isara ang ibang app na gumagamit nito at subukan ulit.",
    sampleNotice:
      "Test sound ito, hindi binigkas na tanong. Ikokonekta mamaya ang nasuring audio ng tanong.",
    stopAudio: "Ihinto ang audio",
    loading: "Nilo-load ang audio…",
    audioFailed:
      "Hindi ma-play ang audio. Subukang i-replay, o magpatuloy gamit ang tanong sa screen.",
  },
  id: {
    unsupported: "Gunakan browser yang didukung melalui HTTPS atau localhost.",
    oversized:
      "Rekaman melebihi 3 MB dan dihapus. Coba jawaban yang lebih singkat.",
    empty: "Tidak ada audio yang terekam. Silakan coba lagi.",
    failed: "Perekaman gagal. Periksa mikrofon Anda lalu coba lagi.",
    denied:
      "Izin mikrofon ditolak. Izinkan akses di pengaturan situs lalu coba lagi.",
    missing: "Mikrofon tidak ditemukan. Sambungkan mikrofon lalu coba lagi.",
    busy: "Mikrofon tidak tersedia. Tutup aplikasi lain yang memakainya lalu coba lagi.",
    sampleNotice:
      "Ini suara uji, bukan pertanyaan yang diucapkan. Audio pertanyaan yang ditinjau akan dihubungkan nanti.",
    stopAudio: "Hentikan audio",
    loading: "Memuat audio…",
    audioFailed:
      "Audio tidak dapat diputar. Coba putar ulang, atau lanjutkan dengan pertanyaan di layar.",
  },
};

// Connected UI wording overrides the legacy local-only recording demo.
const connected: Partial<Record<Language, Partial<AudioCopy>>> = {
  en: {
    play: "Play / replay prompt",
    playing: "Playing audio. Recording is disabled.",
    prompt: "Prompt audio",
    notice:
      "Releasing the recording sends it to the application backend unless browser mock mode is enabled.",
    ready:
      "Recording captured for the interview. Check the proposed answer before confirming.",
  },
  zh: {
    play: "播放／重播提示",
    playing: "正在播放音频，录音已禁用。",
    prompt: "提示音频",
    notice: "松开录音按钮后，音频会发送到应用后端；浏览器模拟模式除外。",
    ready: "录音已用于问答。请在确认前检查拟定答案。",
  },
  ms: {
    play: "Main / ulang arahan",
    playing: "Audio dimainkan. Rakaman dinyahdayakan.",
    prompt: "Audio arahan",
    notice:
      "Melepaskan butang menghantar rakaman ke pelayan aplikasi kecuali dalam mod simulasi pelayar.",
    ready:
      "Rakaman diterima untuk temu bual. Semak cadangan jawapan sebelum mengesahkan.",
  },
  ta: {
    play: "ஒலி அறிவிப்பை இயக்கு / மீண்டும் இயக்கு",
    playing: "ஒலி இயங்குகிறது. பதிவு முடக்கப்பட்டுள்ளது.",
    prompt: "ஒலி அறிவிப்பு",
    notice:
      "பொத்தானை விடுவித்ததும் பதிவு பயன்பாட்டு சேவையகத்திற்கு அனுப்பப்படும்; உலாவி உருவகப்படுத்தல் முறையில் மட்டும் அனுப்பப்படாது.",
    ready:
      "நேர்காணலுக்கான பதிவு பெறப்பட்டது. உறுதிப்படுத்தும் முன் முன்மொழியப்பட்ட பதிலைச் சரிபார்க்கவும்.",
  },
  bn: {
    play: "নির্দেশনা চালান / আবার চালান",
    playing: "অডিও চলছে। রেকর্ডিং বন্ধ আছে।",
    prompt: "নির্দেশনার অডিও",
  },
  tl: {
    play: "I-play / i-replay ang tanong",
    playing: "Nagpe-play ang audio. Naka-disable ang pag-record.",
    prompt: "Audio ng tanong",
  },
  id: {
    play: "Putar / putar ulang pertanyaan",
    playing: "Audio sedang diputar. Perekaman dinonaktifkan.",
    prompt: "Audio pertanyaan",
  },
};

/** Input: language | Action: layer English, drafts, connected wording | Output: copy. */
export const audioCopy = (language: Language): AudioCopy => ({
  ...en,
  ...connected.en,
  ...drafts[language],
  ...connected[language],
});
