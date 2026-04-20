import { useState, useRef, useEffect } from 'react';
import './App.css';
import { useVoiceRecorder } from './hooks/useVoiceRecorder';

function App() {
  const [activeTab, setActiveTab] = useState('chat'); // 'chat' or 'scripts'
  const [messages, setMessages] = useState([
    { role: 'ai', content: 'Привет! Я твой AI-помощник по досугу в Алматы. Куда хочешь сходить сегодня? Спроси меня голосом!' }
  ]);
  const [status, setStatus] = useState('ГОТОВ');
  
  // Script state
  const [originalScript, setOriginalScript] = useState('');
  const [refinedScript, setRefinedScript] = useState('');
  const [isProcessingScript, setIsProcessingScript] = useState(false);
  const [outputPath, setOutputPath] = useState('');
  const [voices, setVoices] = useState([]);
  const [selectedVoice, setSelectedVoice] = useState('ru-RU-SvetlanaNeural');
  const [playbackSource, setPlaybackSource] = useState('refined'); // 'original' or 'refined'

  // Audio Player State
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [audioUrl, setAudioUrl] = useState('');

  const audioRef = useRef(new Audio());
  const chatEndRef = useRef(null);
  const fileInputRef = useRef(null);
  const progressBarRef = useRef(null);

  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    if (activeTab === 'chat') scrollToBottom();
  }, [messages, activeTab]);

  // Fetch voices
  useEffect(() => {
    fetch('http://localhost:8000/api/tts/voices')
      .then(res => res.json())
      .then(data => {
        setVoices(data);
        if (data.length > 0) setSelectedVoice(data[0].id);
      })
      .catch(err => console.error("Failed to fetch voices", err));
  }, []);

  // Audio Player Logic
  useEffect(() => {
    const audio = audioRef.current;
    
    const updateTime = () => setCurrentTime(audio.currentTime);
    const updateDuration = () => setDuration(audio.duration);
    const onEnded = () => {
      setIsPlaying(false);
      setCurrentTime(0);
      setStatus('ГОТОВ');
    };

    audio.addEventListener('timeupdate', updateTime);
    audio.addEventListener('loadedmetadata', updateDuration);
    audio.addEventListener('ended', onEnded);

    return () => {
      audio.removeEventListener('timeupdate', updateTime);
      audio.removeEventListener('loadedmetadata', updateDuration);
      audio.removeEventListener('ended', onEnded);
    };
  }, []);

  const togglePlayPause = () => {
    if (!audioUrl) return;
    if (isPlaying) {
      audioRef.current.pause();
    } else {
      audioRef.current.play();
    }
    setIsPlaying(!isPlaying);
  };

  const stopAudio = () => {
    audioRef.current.pause();
    audioRef.current.currentTime = 0;
    setIsPlaying(false);
    setCurrentTime(0);
  };

  const handleProgressChange = (e) => {
    const rect = progressBarRef.current.getBoundingClientRect();
    const pos = (e.clientX - rect.left) / rect.width;
    const seekTime = pos * duration;
    audioRef.current.currentTime = seekTime;
    setCurrentTime(seekTime);
  };

  const formatTime = (time) => {
    const minutes = Math.floor(time / 60);
    const seconds = Math.floor(time % 60);
    return `${minutes}:${seconds < 10 ? '0' : ''}${seconds}`;
  };

  const onStopRecording = async (blob) => {
    if (!blob || blob.size < 1000) {
      setMessages(prev => [...prev, { role: 'ai', content: 'Запись слишком короткая. Пожалуйста, удерживайте кнопку чуть дольше.' }]);
      setStatus('ГОТОВ');
      return;
    }

    setStatus('ОБРАБОТКА');
    const formData = new FormData();
    formData.append('audio', blob, 'voice.webm');

    try {
      const response = await fetch('http://localhost:8000/api/voice', { method: 'POST', body: formData });
      const data = await response.json();
      
      if (data.error) throw new Error(data.response_text || 'Ошибка сервера');

      if (data.transcription) {
        setMessages(prev => [...prev, { role: 'user', content: data.transcription }, { role: 'ai', content: data.response_text }]);
      } else {
        setMessages(prev => [...prev, { role: 'ai', content: data.response_text }]);
      }

      if (data.audio_url) {
        setStatus('ГОВОРЮ');
        setAudioUrl(data.audio_url);
        audioRef.current.src = `http://localhost:8000${data.audio_url}`;
        audioRef.current.play();
        setIsPlaying(true);
      } else {
        setStatus('ГОТОВ');
      }
    } catch (err) {
      setMessages(prev => [...prev, { role: 'ai', content: `Ошибка: ${err.message}` }]);
      setStatus('ГОТОВ');
    }
  };

  const { isRecording, startRecording, stopRecording } = useVoiceRecorder(onStopRecording);

  const toggleRecording = () => {
    if (isRecording) {
      stopRecording();
    } else {
      setStatus('ЗАПИСЬ');
      startRecording();
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    try {
      setIsProcessingScript(true);
      const res = await fetch('http://localhost:8000/api/scripts/upload', { method: 'POST', body: formData });
      const data = await res.json();
      setOriginalScript(data.content);
      setRefinedScript('');
      setAudioUrl('');
      setOutputPath('');
    } catch (err) {
      alert('Ошибка при загрузке');
    } finally {
      setIsProcessingScript(false);
    }
  };

  const runAnalysis = async () => {
    if (!originalScript) return;
    try {
      setIsProcessingScript(true);
      const res = await fetch('http://localhost:8000/api/scripts/process', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: originalScript, voice_id: selectedVoice })
      });
      const data = await res.json();
      setRefinedScript(data.refined_text);
      setAudioUrl(data.audio_url);
      setOutputPath(data.output_path);
    } catch (err) {
      alert('Ошибка при анализе');
    } finally {
      setIsProcessingScript(false);
    }
  };

  const runSynthesis = async () => {
    const textToSpeech = playbackSource === 'original' ? originalScript : refinedScript;
    if (!textToSpeech) return;
    try {
      setIsProcessingScript(true);
      const res = await fetch('http://localhost:8000/api/scripts/process', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          text: originalScript, 
          refined_text: textToSpeech, 
          voice_id: selectedVoice 
        })
      });
      const data = await res.json();
      setAudioUrl(data.audio_url);
      setOutputPath(data.output_path);
      audioRef.current.src = `http://localhost:8000${data.audio_url}`;
      audioRef.current.play();
      setIsPlaying(true);
    } catch (err) {
      alert('Ошибка при озвучке');
    } finally {
      setIsProcessingScript(false);
    }
  };

  return (
    <div className="main-container glass">
      <header className="header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>
          <h1>🎙️ AI Voice Studio Premium</h1>
          <nav className="tabs">
            <button className={`tab-btn ${activeTab === 'chat' ? 'active' : ''}`} onClick={() => setActiveTab('chat')}>Ассистент</button>
            <button className={`tab-btn ${activeTab === 'scripts' ? 'active' : ''}`} onClick={() => setActiveTab('scripts')}>Сценарии</button>
          </nav>
        </div>
        <div className="voice-selector" style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <span style={{ fontSize: '0.8rem', color: '#94a3b8' }}>Голос:</span>
          <select 
            className="voice-select" 
            value={selectedVoice} 
            onChange={(e) => setSelectedVoice(e.target.value)}
          >
            {voices.map(v => <option key={v.id} value={v.id}>{v.name}</option>)}
          </select>
        </div>
      </header>

      {activeTab === 'chat' ? (
        <>
          <main className="chat-area">
            {messages.map((msg, idx) => <div key={idx} className={`message ${msg.role}`}>{msg.content}</div>)}
            {status === 'ОБРАБОТКА' && <div className="message ai"><div className="loading-dots"><div className="dot"></div><div className="dot"></div><div className="dot"></div></div></div>}
            <div ref={chatEndRef} />
          </main>
          <footer className="controls">
            <div className="record-container" style={{ position: 'relative' }}>
              <div className="status-label">{status}</div>
              <button className={`record-btn ${isRecording ? 'recording' : ''}`} onClick={toggleRecording} disabled={status === 'ОБРАБОТКА' || status === 'ГОВОРЮ'}>
                {isRecording ? <svg viewBox="0 0 24 24"><rect x="6" y="6" width="12" height="12" rx="2" /></svg> : <svg viewBox="0 0 24 24"><path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3z"/><path d="M17 11c0 2.76-2.24 5-5 5s-5-2.24-5-5H5c0 3.53 2.61 6.43 6 6.92V21h2v-3.08c3.39-.49 6-3.39 6-6.92h-2z"/></svg>}
              </button>
            </div>
          </footer>
        </>
      ) : (
        <main className="script-processor">
          {!originalScript ? (
            <div className="upload-section" onClick={() => fileInputRef.current.click()}>
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4M17 8l-5-5-5 5M12 3v12"/></svg>
              <p>Нажмите для загрузки сценария (.txt)</p>
              <input type="file" ref={fileInputRef} onChange={handleFileUpload} style={{ display: 'none' }} accept=".txt" />
            </div>
          ) : (
            <>
            <div className="script-preview">
              <div className="preview-column">
                <h3>Оригинальный текст</h3>
                <div className="content-box">{originalScript}</div>
              </div>
              <div className="preview-column">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <h3>Редактирование доработки</h3>
                  <div className="source-toggle">
                    <button className={`source-btn ${playbackSource === 'original' ? 'active' : ''}`} onClick={() => setPlaybackSource('original')}>Оригинал</button>
                    <button className={`source-btn ${playbackSource === 'refined' ? 'active' : ''}`} onClick={() => setPlaybackSource('refined')}>ИИ Доработка</button>
                  </div>
                </div>
                <textarea 
                  className="edit-box" 
                  value={refinedScript} 
                  onChange={(e) => setRefinedScript(e.target.value)}
                  placeholder="Здесь появится адаптированный текст..."
                />
              </div>
            </div>

            {audioUrl && (
              <div className="player-panel">
                <div className="player-controls">
                  <button className="play-pause-btn" onClick={togglePlayPause}>
                    {isPlaying ? <svg width="24" height="24" viewBox="0 0 24 24"><path fill="currentColor" d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg> : <svg width="24" height="24" viewBox="0 0 24 24"><path fill="currentColor" d="M8 5v14l11-7z"/></svg>}
                  </button>
                  <button className="stop-btn" onClick={stopAudio}>
                    <svg width="18" height="18" viewBox="0 0 24 24"><path fill="currentColor" d="M6 6h12v12H6z"/></svg>
                  </button>
                  <div className="progress-container">
                    <div className="progress-bar" ref={progressBarRef} onClick={handleProgressChange}>
                      <div className="progress-fill" style={{ width: `${(currentTime/duration)*100}%` }}></div>
                    </div>
                    <div className="time-info">
                      <span>{formatTime(currentTime)}</span>
                      <span>{formatTime(duration)}</span>
                    </div>
                  </div>
                </div>
              </div>
            )}

            <div className="action-bar">
              <button className="tab-btn" onClick={() => {setOriginalScript(''); setRefinedScript(''); setAudioUrl('');}}>Сбросить</button>
              <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                {outputPath && <span style={{ fontSize: '0.75rem', color: '#10b981' }}>✅ Сохранено в output</span>}
                {!refinedScript ? (
                  <button className="primary-btn" onClick={runAnalysis} disabled={isProcessingScript}>
                    {isProcessingScript ? 'Анализ...' : '1. Анализировать'}
                  </button>
                ) : (
                  <button className="primary-btn" onClick={runSynthesis} disabled={isProcessingScript}>
                    {isProcessingScript ? 'Синтез...' : '2. Озвучить и Сохранить'}
                  </button>
                )}
              </div>
            </div>
            </>
          )}
        </main>
      )}
    </div>
  );
}

export default App;
