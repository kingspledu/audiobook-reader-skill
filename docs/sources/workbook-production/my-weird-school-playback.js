const toast = document.getElementById('toast');
let activeButton;
let activeAudio;
let toastTimer;
let playbackToken = 0;

function stopSpeaking() {
  playbackToken++;
  const audio = activeAudio;
  activeAudio = null;
  if (audio) {
    audio.pause();
    audio.removeAttribute('src');
    audio.load();
  }
  window.speechSynthesis?.cancel();
  activeButton?.classList.remove('is-speaking');
  activeButton = null;
}

function showToast(message) {
  clearTimeout(toastTimer);
  toast.textContent = message;
  toast.classList.add('is-visible');
  toastTimer = setTimeout(() => toast.classList.remove('is-visible'), 3000);
}

function playButton(button) {
  stopSpeaking();
  clearTimeout(toastTimer);
  toast.classList.remove('is-visible');
  activeButton = button;
  const token = playbackToken;
  const finish = () => {
    if (token === playbackToken) stopSpeaking();
  };
  const fail = (message) => {
    if (token !== playbackToken) return;
    finish();
    showToast(message);
  };

  if (button.dataset.mp3) {
    const audio = new Audio(button.dataset.mp3);
    activeAudio = audio;
    const onError = () => fail('음원을 불러오지 못했습니다. 버튼을 다시 눌러 주세요.');
    audio.addEventListener('error', onError);
    audio.addEventListener('playing', () => {
      if (token === playbackToken) button.classList.add('is-speaking');
    });
    audio.addEventListener('ended', finish);
    audio.play().catch(onError);
    return;
  }

  const synth = window.speechSynthesis;
  if (!synth) {
    fail('이 브라우저에서는 음성 재생을 지원하지 않습니다.');
    return;
  }
  let played = false;
  const play = () => {
    if (played || token !== playbackToken) return;
    played = true;
    const voices = synth.getVoices();
    const voice = voices.find(v => /^en-US$/i.test(v.lang) && /natural|google|samantha|zira|microsoft/i.test(v.name)) ||
      voices.find(v => /^en-US/i.test(v.lang)) || voices.find(v => /^en/i.test(v.lang));
    const utterance = new SpeechSynthesisUtterance(button.dataset.speech);
    utterance.lang = voice?.lang || 'en-US';
    if (voice) utterance.voice = voice;
    utterance.rate = .7;
    utterance.onend = finish;
    utterance.onerror = event => {
      if (['canceled', 'interrupted'].includes(event.error)) finish();
      else fail('음성을 재생하지 못했습니다.');
    };
    button.classList.add('is-speaking');
    synth.speak(utterance);
  };
  if (synth.getVoices().length) play();
  else {
    synth.addEventListener('voiceschanged', play, {once: true});
    setTimeout(play, 500);
  }
}

window.addEventListener('pagehide', stopSpeaking);
