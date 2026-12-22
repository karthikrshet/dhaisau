// Everything the volunteer reads. The consent text is version 2026-12: if you change its meaning in any language,
// change FORM here and CONSENT in src/dhaisau/collect.py together.
export const FORM = '2026-12';

// Set to true once a native speaker has compared the text with the English one. Until then the page says so.
export const REVIEWED = { en: true, hi: false, kn: false };
export const NOT_REVIEWED = {
  hi: 'इस अनुवाद की जाँच अभी किसी हिंदी भाषी ने नहीं की है। कहीं फ़र्क़ हो, तो अंग्रेज़ी वाला पाठ मान्य है।',
  kn: 'ಈ ಅನುವಾದವನ್ನು ಕನ್ನಡ ಮಾತೃಭಾಷೆಯವರು ಇನ್ನೂ ಪರಿಶೀಲಿಸಿಲ್ಲ. ವ್ಯತ್ಯಾಸ ಇದ್ದರೆ ಇಂಗ್ಲಿಷ್ ಪಠ್ಯವೇ ಮಾನ್ಯ.',
};

export const WORDS = {
  en: {
    title: 'Lend your voice',
    lead: 'Read 40 short sentences about money. It takes about 8 minutes. Your recordings help test whether speech systems hear Indian amounts correctly.',
    facts: [
      ['Who runs this', 'Karthik Rajesh Shet, for the open-source project dhaisau.'],
      ['What is kept', 'Your recordings, your first language, state, age group and where you recorded. Never your name, number or email. A random code stands for you.'],
      ['What could go wrong', 'A voice can sometimes be recognised, even without a name. If recordings are published, copies that others have downloaded cannot be called back.'],
      ['It is your choice', 'You may say no, or stop at any time, for any reason. It has no effect on your job, internship, marks or pay. You are not paid.'],
      ['Changing your mind', 'Send your code to the address below. Your recordings are deleted from our copy and left out of every later release.'],
      ['Where it goes', 'This page sends nothing anywhere. At the end you get one file, and you decide whether to send it.'],
    ],
    must: ['I am 18 or older.', 'I have read this, and I agree to be recorded and to dhaisau keeping my recordings for this test.'],
    may: {
      publish: 'My recordings may be published, so that anyone can download them and repeat the test.',
      services: 'My recordings may be sent to speech companies, to test how well they listen. They may handle them under their own rules, including outside India.',
      train: 'My recordings may be used to make speech models better.',
    },
    mayTitle: 'These three are optional. You can take part without them.',
    about: 'About you', language: 'First language', region: 'State you grew up in', age: 'Age group', place: 'Where are you now?',
    places: { quiet: 'A quiet room', home: 'A normal room with some noise', street: 'Outside or on the street' },
    begin: 'Start', record: 'Record', stop: 'Stop', again: 'Record again', next: 'Next', skip: 'Skip',
    say: 'Read this aloud the way you would really say it.', of: 'of', wait: 'One moment',
    short: 'That was very short. Please record it again.', long: 'That was too long. Please record it again.',
    quiet: 'That was very quiet. Hold the phone closer.', loud: 'That was too loud. Hold the phone further away.',
    mic: 'The microphone is not available. Allow it in the browser and try again.', sheet: 'This sheet could not be loaded. Check the link you were given.',
    doneTitle: 'Thank you', done: 'Write this code down. You need it if you change your mind later.',
    send: 'Save the file, then send it to the person who invited you.', save: 'Save my file', share: 'Send my file', none: 'You skipped every sentence, so there is nothing to save.',
    leave: 'Keep this page open until you finish. Closing it deletes the recordings.', contact: 'Questions, or want to leave',
  },
  hi: {
    title: 'अपनी आवाज़ दीजिए',
    lead: 'पैसों से जुड़े 40 छोटे वाक्य पढ़िए। लगभग 8 मिनट लगेंगे। आपकी रिकॉर्डिंग से यह जाँचा जाएगा कि मशीनें भारतीय रकम सही सुनती हैं या नहीं।',
    facts: [
      ['यह कौन चला रहा है', 'कार्तिक राजेश शेट, ओपन-सोर्स प्रोजेक्ट dhaisau के लिए।'],
      ['क्या रखा जाता है', 'आपकी रिकॉर्डिंग, पहली भाषा, राज्य, उम्र का वर्ग और आपने कहाँ रिकॉर्ड किया। आपका नाम, नंबर या ईमेल कभी नहीं। आपकी जगह एक कोड लिखा जाता है।'],
      ['क्या जोखिम है', 'नाम न होने पर भी कभी-कभी आवाज़ पहचानी जा सकती है। रिकॉर्डिंग प्रकाशित हो जाए, तो दूसरों की डाउनलोड की हुई कॉपी वापस नहीं ली जा सकती।'],
      ['फ़ैसला आपका है', 'आप मना कर सकते हैं, या कभी भी, किसी भी वजह से रुक सकते हैं। इससे आपकी नौकरी, इंटर्नशिप, अंक या वेतन पर कोई असर नहीं पड़ेगा। इसके पैसे नहीं मिलते।'],
      ['मन बदल जाए तो', 'अपना कोड नीचे दिए पते पर भेजिए। हमारी कॉपी से आपकी रिकॉर्डिंग मिटा दी जाएगी और आगे किसी संस्करण में नहीं होगी।'],
      ['रिकॉर्डिंग कहाँ जाती है', 'यह पेज कहीं कुछ नहीं भेजता। अंत में आपको एक फ़ाइल मिलती है। उसे भेजना है या नहीं, यह आप तय करते हैं।'],
    ],
    must: ['मेरी उम्र 18 साल या उससे ज़्यादा है।', 'मैंने यह पढ़ लिया है। मुझे मंज़ूर है कि मेरी आवाज़ रिकॉर्ड हो और dhaisau इस जाँच के लिए उसे रखे।'],
    may: {
      publish: 'मेरी रिकॉर्डिंग प्रकाशित की जा सकती है, ताकि कोई भी उसे डाउनलोड करके जाँच दोहरा सके।',
      services: 'मेरी रिकॉर्डिंग स्पीच कंपनियों को भेजी जा सकती है, ताकि जाँचा जाए कि वे कितना सही सुनती हैं। वे उसे अपने नियमों के हिसाब से रखेंगी, भारत के बाहर भी।',
      train: 'मेरी रिकॉर्डिंग से स्पीच मॉडल बेहतर बनाए जा सकते हैं।',
    },
    mayTitle: 'ये तीनों ज़रूरी नहीं हैं। इनके बिना भी आप हिस्सा ले सकते हैं।',
    about: 'आपके बारे में', language: 'पहली भाषा', region: 'आप किस राज्य में बड़े हुए', age: 'उम्र', place: 'आप अभी कहाँ हैं?',
    places: { quiet: 'शांत कमरे में', home: 'आम कमरे में, थोड़ा शोर है', street: 'बाहर या सड़क पर' },
    begin: 'शुरू करें', record: 'रिकॉर्ड करें', stop: 'रोकें', again: 'फिर से रिकॉर्ड करें', next: 'आगे', skip: 'छोड़ें',
    say: 'इसे वैसे ही बोलिए जैसे आप सच में बोलते हैं।', of: '/', wait: 'एक पल',
    short: 'यह बहुत छोटी थी। फिर से रिकॉर्ड कीजिए।', long: 'यह बहुत लंबी थी। फिर से रिकॉर्ड कीजिए।',
    quiet: 'आवाज़ बहुत धीमी थी। फ़ोन पास रखिए।', loud: 'आवाज़ बहुत तेज़ थी। फ़ोन थोड़ा दूर रखिए।',
    mic: 'माइक नहीं चल रहा। ब्राउज़र में अनुमति दीजिए और फिर कोशिश कीजिए।', sheet: 'यह सूची नहीं खुली। मिला हुआ लिंक जाँच लीजिए।',
    doneTitle: 'धन्यवाद', done: 'यह कोड लिख लीजिए। बाद में मन बदले तो इसकी ज़रूरत पड़ेगी।',
    send: 'फ़ाइल सेव कीजिए, फिर उसे भेजिए जिसने आपको बुलाया था।', save: 'मेरी फ़ाइल सेव करें', share: 'मेरी फ़ाइल भेजें', none: 'आपने सारे वाक्य छोड़ दिए, इसलिए सेव करने को कुछ नहीं है।',
    leave: 'पूरा होने तक यह पेज खुला रखिए। बंद करने पर रिकॉर्डिंग मिट जाएगी।', contact: 'सवाल हो, या हटना हो',
  },
  kn: {
    title: 'ನಿಮ್ಮ ಧ್ವನಿ ಕೊಡಿ',
    lead: 'ಹಣದ ಬಗ್ಗೆ 40 ಚಿಕ್ಕ ವಾಕ್ಯಗಳನ್ನು ಓದಿ. ಸುಮಾರು 8 ನಿಮಿಷ ಬೇಕು. ಯಂತ್ರಗಳು ನಮ್ಮ ಮೊತ್ತಗಳನ್ನು ಸರಿಯಾಗಿ ಕೇಳುತ್ತವೆಯೇ ಎಂದು ನಿಮ್ಮ ರೆಕಾರ್ಡಿಂಗ್ ಮೂಲಕ ಪರೀಕ್ಷಿಸುತ್ತೇವೆ.',
    facts: [
      ['ಇದನ್ನು ನಡೆಸುವವರು', 'ಕಾರ್ತಿಕ್ ರಾಜೇಶ್ ಶೇಟ್, dhaisau ಎಂಬ ಓಪನ್ ಸೋರ್ಸ್ ಪ್ರಾಜೆಕ್ಟ್‌ಗಾಗಿ.'],
      ['ಏನು ಇಟ್ಟುಕೊಳ್ಳುತ್ತೇವೆ', 'ನಿಮ್ಮ ರೆಕಾರ್ಡಿಂಗ್, ಮಾತೃಭಾಷೆ, ರಾಜ್ಯ, ವಯಸ್ಸಿನ ಗುಂಪು, ಎಲ್ಲಿ ರೆಕಾರ್ಡ್ ಮಾಡಿದಿರಿ ಎಂಬುದು. ನಿಮ್ಮ ಹೆಸರು, ಫೋನ್ ನಂಬರ್ ಅಥವಾ ಇಮೇಲ್ ಎಂದಿಗೂ ಇಲ್ಲ. ನಿಮ್ಮ ಬದಲು ಒಂದು ಕೋಡ್ ಇರುತ್ತದೆ.'],
      ['ಅಪಾಯ ಏನು', 'ಹೆಸರು ಇಲ್ಲದಿದ್ದರೂ ಕೆಲವೊಮ್ಮೆ ಧ್ವನಿಯನ್ನು ಗುರುತಿಸಬಹುದು. ರೆಕಾರ್ಡಿಂಗ್ ಪ್ರಕಟವಾದರೆ, ಬೇರೆಯವರು ಡೌನ್‌ಲೋಡ್ ಮಾಡಿದ ಪ್ರತಿಗಳನ್ನು ಹಿಂಪಡೆಯಲು ಆಗುವುದಿಲ್ಲ.'],
      ['ನಿರ್ಧಾರ ನಿಮ್ಮದು', 'ನೀವು ಬೇಡ ಎನ್ನಬಹುದು, ಅಥವಾ ಯಾವಾಗ ಬೇಕಾದರೂ ನಿಲ್ಲಿಸಬಹುದು. ಇದರಿಂದ ನಿಮ್ಮ ಕೆಲಸ, ಇಂಟರ್ನ್‌ಶಿಪ್, ಅಂಕ ಅಥವಾ ಸಂಬಳದ ಮೇಲೆ ಯಾವ ಪರಿಣಾಮವೂ ಇಲ್ಲ. ಇದಕ್ಕೆ ಹಣ ಕೊಡುವುದಿಲ್ಲ.'],
      ['ಮನಸ್ಸು ಬದಲಾದರೆ', 'ನಿಮ್ಮ ಕೋಡ್ ಅನ್ನು ಕೆಳಗಿನ ವಿಳಾಸಕ್ಕೆ ಕಳಿಸಿ. ನಮ್ಮ ಪ್ರತಿಯಿಂದ ನಿಮ್ಮ ರೆಕಾರ್ಡಿಂಗ್ ಅಳಿಸುತ್ತೇವೆ. ಮುಂದಿನ ಯಾವ ಆವೃತ್ತಿಯಲ್ಲೂ ಅದು ಇರುವುದಿಲ್ಲ.'],
      ['ಇದು ಎಲ್ಲಿಗೆ ಹೋಗುತ್ತದೆ', 'ಈ ಪುಟ ಎಲ್ಲಿಗೂ ಏನನ್ನೂ ಕಳಿಸುವುದಿಲ್ಲ. ಕೊನೆಗೆ ನಿಮಗೆ ಒಂದು ಫೈಲ್ ಸಿಗುತ್ತದೆ. ಅದನ್ನು ಕಳಿಸಬೇಕೇ ಎಂದು ನೀವೇ ನಿರ್ಧರಿಸಿ.'],
    ],
    must: ['ನನಗೆ 18 ವರ್ಷ ಅಥವಾ ಅದಕ್ಕಿಂತ ಹೆಚ್ಚು ವಯಸ್ಸಾಗಿದೆ.', 'ನಾನು ಇದನ್ನು ಓದಿದ್ದೇನೆ. ನನ್ನ ಧ್ವನಿ ರೆಕಾರ್ಡ್ ಮಾಡಲು ಮತ್ತು ಈ ಪರೀಕ್ಷೆಗಾಗಿ dhaisau ಅದನ್ನು ಇಟ್ಟುಕೊಳ್ಳಲು ಒಪ್ಪುತ್ತೇನೆ.'],
    may: {
      publish: 'ನನ್ನ ರೆಕಾರ್ಡಿಂಗ್ ಪ್ರಕಟಿಸಬಹುದು. ಯಾರು ಬೇಕಾದರೂ ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ ಪರೀಕ್ಷೆಯನ್ನು ಮತ್ತೆ ಮಾಡಬಹುದು.',
      services: 'ಎಷ್ಟು ಸರಿಯಾಗಿ ಕೇಳುತ್ತವೆ ಎಂದು ಪರೀಕ್ಷಿಸಲು ನನ್ನ ರೆಕಾರ್ಡಿಂಗ್ ಅನ್ನು ಸ್ಪೀಚ್ ಕಂಪನಿಗಳಿಗೆ ಕಳಿಸಬಹುದು. ಅವರು ಅದನ್ನು ತಮ್ಮ ನಿಯಮಗಳ ಪ್ರಕಾರ, ಭಾರತದ ಹೊರಗೂ, ಇಟ್ಟುಕೊಳ್ಳಬಹುದು.',
      train: 'ಸ್ಪೀಚ್ ಮಾದರಿಗಳನ್ನು ಉತ್ತಮಗೊಳಿಸಲು ನನ್ನ ರೆಕಾರ್ಡಿಂಗ್ ಬಳಸಬಹುದು.',
    },
    mayTitle: 'ಈ ಮೂರು ಕಡ್ಡಾಯವಲ್ಲ. ಇವುಗಳಿಗೆ ಒಪ್ಪದೆಯೂ ನೀವು ಭಾಗವಹಿಸಬಹುದು.',
    about: 'ನಿಮ್ಮ ಬಗ್ಗೆ', language: 'ಮಾತೃಭಾಷೆ', region: 'ನೀವು ಬೆಳೆದ ರಾಜ್ಯ', age: 'ವಯಸ್ಸು', place: 'ಈಗ ಎಲ್ಲಿದ್ದೀರಿ?',
    places: { quiet: 'ಶಾಂತವಾದ ಕೋಣೆಯಲ್ಲಿ', home: 'ಸಾಮಾನ್ಯ ಕೋಣೆಯಲ್ಲಿ, ಸ್ವಲ್ಪ ಶಬ್ದ ಇದೆ', street: 'ಹೊರಗೆ ಅಥವಾ ರಸ್ತೆಯಲ್ಲಿ' },
    begin: 'ಶುರು ಮಾಡಿ', record: 'ರೆಕಾರ್ಡ್ ಮಾಡಿ', stop: 'ನಿಲ್ಲಿಸಿ', again: 'ಮತ್ತೆ ರೆಕಾರ್ಡ್ ಮಾಡಿ', next: 'ಮುಂದೆ', skip: 'ಬಿಟ್ಟುಬಿಡಿ',
    say: 'ನೀವು ನಿಜವಾಗಿ ಹೇಳುವ ಹಾಗೆಯೇ ಇದನ್ನು ಜೋರಾಗಿ ಓದಿ.', of: '/', wait: 'ಒಂದು ಕ್ಷಣ',
    short: 'ಇದು ತುಂಬಾ ಚಿಕ್ಕದಾಗಿತ್ತು. ಮತ್ತೆ ರೆಕಾರ್ಡ್ ಮಾಡಿ.', long: 'ಇದು ತುಂಬಾ ಉದ್ದವಾಗಿತ್ತು. ಮತ್ತೆ ರೆಕಾರ್ಡ್ ಮಾಡಿ.',
    quiet: 'ಧ್ವನಿ ತುಂಬಾ ಕಡಿಮೆ ಇತ್ತು. ಫೋನ್ ಹತ್ತಿರ ಹಿಡಿಯಿರಿ.', loud: 'ಧ್ವನಿ ತುಂಬಾ ಜೋರಾಗಿತ್ತು. ಫೋನ್ ಸ್ವಲ್ಪ ದೂರ ಹಿಡಿಯಿರಿ.',
    mic: 'ಮೈಕ್ ಸಿಗುತ್ತಿಲ್ಲ. ಬ್ರೌಸರ್‌ನಲ್ಲಿ ಅನುಮತಿ ಕೊಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.', sheet: 'ಈ ಪಟ್ಟಿ ತೆರೆಯಲಿಲ್ಲ. ನಿಮಗೆ ಕೊಟ್ಟ ಲಿಂಕ್ ನೋಡಿ.',
    doneTitle: 'ಧನ್ಯವಾದಗಳು', done: 'ಈ ಕೋಡ್ ಬರೆದಿಟ್ಟುಕೊಳ್ಳಿ. ಮುಂದೆ ಮನಸ್ಸು ಬದಲಾದರೆ ಇದು ಬೇಕಾಗುತ್ತದೆ.',
    send: 'ಫೈಲ್ ಉಳಿಸಿ, ನಂತರ ನಿಮ್ಮನ್ನು ಕರೆದವರಿಗೆ ಕಳಿಸಿ.', save: 'ನನ್ನ ಫೈಲ್ ಉಳಿಸಿ', share: 'ನನ್ನ ಫೈಲ್ ಕಳಿಸಿ', none: 'ನೀವು ಎಲ್ಲ ವಾಕ್ಯಗಳನ್ನು ಬಿಟ್ಟಿದ್ದೀರಿ. ಉಳಿಸಲು ಏನೂ ಇಲ್ಲ.',
    leave: 'ಮುಗಿಯುವವರೆಗೆ ಈ ಪುಟ ತೆರೆದಿಡಿ. ಮುಚ್ಚಿದರೆ ರೆಕಾರ್ಡಿಂಗ್ ಅಳಿಸಿಹೋಗುತ್ತದೆ.', contact: 'ಪ್ರಶ್ನೆ ಇದ್ದರೆ, ಅಥವಾ ಹಿಂದೆ ಸರಿಯಬೇಕಿದ್ದರೆ',
  },
};

export const REGIONS = ['Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh', 'Delhi', 'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh',
  'Jammu and Kashmir', 'Jharkhand', 'Karnataka', 'Kerala', 'Ladakh', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland', 'Odisha',
  'Puducherry', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal', 'Other'];
