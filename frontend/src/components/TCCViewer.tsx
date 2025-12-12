'use client';

import { useState, useEffect, useCallback, useRef } from 'react';
import { Calendar, Clock, CloudRain, Filter, RefreshCw, ChevronDown, ChevronUp, MapPin, Thermometer, X, ZoomIn, FolderInput, CheckCircle2, AlertCircle, Play, Pause, SkipBack, SkipForward, Cog, ChevronLeft, ChevronRight } from 'lucide-react';

interface Detection {
  filename: string;
  date: string;
  time: string;
  datetime: string;
  tccCount: number;
  folder: string;
  outputFolder: string;
  files: {
    mapImage?: string;
    simpleImage?: string;
    rawImage?: string;
    json?: string;
    csv?: string;
  };
}

interface DateGroup {
  date: string;
  displayDate: string;
  detections: Detection[];
}

interface ApiData {
  groups: DateGroup[];
  totalDetections: number;
  totalTCCs: number;
  availableDates: string[];
  availableTimes: string[];
}

interface StatusData {
  pending: { name: string; size: number; modified: string; status: string }[];
  processing: { name: string; size: number; modified: string; status: string }[];
  pendingCount: number;
  processingCount: number;
  archivedCount: number;
  lastChecked: string;
}

export default function TCCViewer() {
  const [data, setData] = useState<ApiData | null>(null);
  const [status, setStatus] = useState<StatusData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedDate, setSelectedDate] = useState<string>('');
  const [startTime, setStartTime] = useState<string>('');
  const [endTime, setEndTime] = useState<string>('');
  const [showFilters, setShowFilters] = useState(false);
  const [fullscreenImage, setFullscreenImage] = useState<string | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [processMessage, setProcessMessage] = useState<string | null>(null);
  
  // Slideshow state
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const [playbackSpeed, setPlaybackSpeed] = useState(2000);
  const [showDetails, setShowDetails] = useState(false);
  const slideshowRef = useRef<NodeJS.Timeout | null>(null);

  const allDetections = data?.groups.flatMap(g => g.detections) || [];

  const processAllFiles = async () => {
    setIsProcessing(true);
    setProcessMessage('Starting processing...');
    try {
      const response = await fetch('/api/process', { method: 'POST' });
      const result = await response.json();
      if (result.success) {
        setProcessMessage('Processing completed! Refreshing...');
        await fetchDetections();
        await fetchStatus();
        setTimeout(() => setProcessMessage(null), 3000);
      } else {
        setProcessMessage(`Error: ${result.error}`);
        setTimeout(() => setProcessMessage(null), 5000);
      }
    } catch (err) {
      setProcessMessage('Failed to start processing');
      setTimeout(() => setProcessMessage(null), 5000);
    } finally {
      setIsProcessing(false);
    }
  };

  const fetchDetections = useCallback(async (showLoading = true) => {
    if (showLoading) setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (selectedDate) params.set('date', selectedDate);
      if (startTime) params.set('startTime', startTime);
      if (endTime) params.set('endTime', endTime);
      const response = await fetch(`/api/detections?${params}`);
      const result = await response.json();
      if (result.success) {
        setData(result.data);
        setCurrentIndex(0);
      } else {
        setError(result.error || 'Failed to fetch detections');
      }
    } catch (err) {
      setError('Failed to connect to server');
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [selectedDate, startTime, endTime]);

  const fetchStatus = useCallback(async () => {
    try {
      const response = await fetch('/api/status');
      const result = await response.json();
      if (result.success) setStatus(result.data);
    } catch (err) {
      console.error('Failed to fetch status:', err);
    }
  }, []);

  useEffect(() => {
    fetchDetections();
    fetchStatus();
  }, []);

  useEffect(() => {
    if (isPlaying && allDetections.length > 0) {
      slideshowRef.current = setInterval(() => {
        setCurrentIndex(prev => (prev + 1) % allDetections.length);
      }, playbackSpeed);
    }
    return () => {
      if (slideshowRef.current) clearInterval(slideshowRef.current);
    };
  }, [isPlaying, allDetections.length, playbackSpeed]);

  const handleFilter = () => fetchDetections();
  const clearFilters = () => {
    setSelectedDate('');
    setStartTime('');
    setEndTime('');
    setTimeout(() => fetchDetections(), 0);
  };
  const formatTime = (time: string) => `${time.slice(0, 2)}:${time.slice(2)} UTC`;
  const getImageUrl = (detection: Detection, imageFile: string) => `/api/files/${detection.folder}/${detection.filename}/${imageFile}`;
  const goToNext = () => setCurrentIndex(prev => (prev + 1) % allDetections.length);
  const goToPrevious = () => setCurrentIndex(prev => (prev - 1 + allDetections.length) % allDetections.length);
  const goToFirst = () => setCurrentIndex(0);
  const goToLast = () => setCurrentIndex(allDetections.length - 1);
  const togglePlayback = () => setIsPlaying(!isPlaying);

  const currentDetection = allDetections[currentIndex];

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-500 via-purple-500 to-pink-500">
      <header className="bg-black/20 backdrop-blur-sm border-b border-white/10">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div className="flex items-center gap-3">
              <CloudRain className="w-8 h-8 text-white" />
              <div>
                <h1 className="text-2xl font-bold text-white">CloudNatics</h1>
                <p className="text-white/70 text-sm">Tropical Cloud Cluster Detection System</p>
              </div>
            </div>
            <button onClick={() => { fetchDetections(); fetchStatus(); }} disabled={loading} className="flex items-center gap-2 px-4 py-2 bg-white/20 hover:bg-white/30 rounded-lg transition-colors text-white">
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
              Refresh
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6">
        {processMessage && (
          <div className={`mb-6 backdrop-blur-sm border rounded-xl p-4 ${processMessage.includes('Error') || processMessage.includes('Failed') ? 'bg-red-500/20 border-red-500/30' : processMessage.includes('completed') ? 'bg-green-500/20 border-green-500/30' : 'bg-blue-500/20 border-blue-500/30'}`}>
            <div className="flex items-center gap-3">
              {isProcessing ? <Cog className="w-5 h-5 text-blue-300 animate-spin" /> : processMessage.includes('completed') ? <CheckCircle2 className="w-5 h-5 text-green-300" /> : <AlertCircle className="w-5 h-5 text-red-300" />}
              <p className="text-white font-medium">{processMessage}</p>
            </div>
          </div>
        )}

        {status && (status.pendingCount > 0 || status.processingCount > 0) && !isProcessing && (
          <div className="mb-6 bg-yellow-500/20 backdrop-blur-sm border border-yellow-500/30 rounded-xl p-4">
            <div className="flex items-center gap-3">
              <FolderInput className="w-5 h-5 text-yellow-300" />
              <div className="flex-1">
                <p className="text-white font-medium">{status.pendingCount > 0 && `${status.pendingCount} file(s) waiting`}{status.pendingCount > 0 && status.processingCount > 0 && '  '}{status.processingCount > 0 && `${status.processingCount} processing`}</p>
              </div>
              <button onClick={processAllFiles} disabled={isProcessing} className="flex items-center gap-2 px-4 py-2 bg-green-500 hover:bg-green-600 disabled:bg-gray-500 rounded-lg transition-colors text-white font-medium">
                <Play className="w-4 h-4" />Process All
              </button>
            </div>
          </div>
        )}

        {data && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <div className="bg-white/10 backdrop-blur-sm rounded-xl p-4 border border-white/20">
              <div className="flex items-center gap-3">
                <div className={`p-2 rounded-lg ${status?.pendingCount ? 'bg-yellow-500/30' : 'bg-gray-500/30'}`}><FolderInput className="w-5 h-5 text-white" /></div>
                <div><p className="text-white/70 text-sm">Pending</p><p className="text-2xl font-bold text-white">{status?.pendingCount || 0}</p></div>
              </div>
            </div>
            <div className="bg-white/10 backdrop-blur-sm rounded-xl p-4 border border-white/20">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-blue-500/30 rounded-lg"><Calendar className="w-5 h-5 text-white" /></div>
                <div><p className="text-white/70 text-sm">Dates</p><p className="text-2xl font-bold text-white">{data.availableDates.length}</p></div>
              </div>
            </div>
            <div className="bg-white/10 backdrop-blur-sm rounded-xl p-4 border border-white/20">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-green-500/30 rounded-lg"><Clock className="w-5 h-5 text-white" /></div>
                <div><p className="text-white/70 text-sm">Detections</p><p className="text-2xl font-bold text-white">{data.totalDetections}</p></div>
              </div>
            </div>
            <div className="bg-white/10 backdrop-blur-sm rounded-xl p-4 border border-white/20">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-purple-500/30 rounded-lg"><CloudRain className="w-5 h-5 text-white" /></div>
                <div><p className="text-white/70 text-sm">TCCs Found</p><p className="text-2xl font-bold text-white">{data.totalTCCs}</p></div>
              </div>
            </div>
          </div>
        )}

        <div className="bg-white/10 backdrop-blur-sm rounded-xl border border-white/20 mb-6">
          <button onClick={() => setShowFilters(!showFilters)} className="w-full flex items-center justify-between p-4 text-white">
            <div className="flex items-center gap-2"><Filter className="w-5 h-5" /><span className="font-medium">Filter by Date & Time</span></div>
            {showFilters ? <ChevronUp className="w-5 h-5" /> : <ChevronDown className="w-5 h-5" />}
          </button>
          {showFilters && (
            <div className="px-4 pb-4 border-t border-white/10 pt-4">
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <div><label className="block text-white/70 text-sm mb-1">Date</label><select value={selectedDate} onChange={(e) => setSelectedDate(e.target.value)} className="w-full bg-white/20 border border-white/30 rounded-lg px-3 py-2 text-white focus:outline-none"><option value="" className="bg-gray-800">All Dates</option>{data?.availableDates.map(date => <option key={date} value={date} className="bg-gray-800">{date}</option>)}</select></div>
                <div><label className="block text-white/70 text-sm mb-1">Start Time</label><select value={startTime} onChange={(e) => setStartTime(e.target.value)} className="w-full bg-white/20 border border-white/30 rounded-lg px-3 py-2 text-white focus:outline-none"><option value="" className="bg-gray-800">Any</option>{data?.availableTimes.map(time => <option key={time} value={time} className="bg-gray-800">{formatTime(time)}</option>)}</select></div>
                <div><label className="block text-white/70 text-sm mb-1">End Time</label><select value={endTime} onChange={(e) => setEndTime(e.target.value)} className="w-full bg-white/20 border border-white/30 rounded-lg px-3 py-2 text-white focus:outline-none"><option value="" className="bg-gray-800">Any</option>{data?.availableTimes.map(time => <option key={time} value={time} className="bg-gray-800">{formatTime(time)}</option>)}</select></div>
                <div className="flex items-end gap-2"><button onClick={handleFilter} className="flex-1 bg-white/20 hover:bg-white/30 text-white px-4 py-2 rounded-lg">Apply</button><button onClick={clearFilters} className="px-4 py-2 border border-white/30 hover:bg-white/10 text-white rounded-lg">Clear</button></div>
              </div>
            </div>
          )}
        </div>

        {loading && <div className="flex items-center justify-center py-20"><div className="text-center"><RefreshCw className="w-12 h-12 text-white animate-spin mx-auto mb-4" /><p className="text-white/70">Loading detections...</p></div></div>}
        {error && <div className="bg-red-500/20 border border-red-500/50 rounded-xl p-6 text-center"><p className="text-white">{error}</p><button onClick={() => fetchDetections()} className="mt-4 px-4 py-2 bg-white/20 hover:bg-white/30 rounded-lg text-white">Try Again</button></div>}
        {!loading && !error && allDetections.length === 0 && <div className="bg-white/10 backdrop-blur-sm rounded-xl p-12 text-center border border-white/20"><CloudRain className="w-16 h-16 text-white/50 mx-auto mb-4" /><h3 className="text-xl font-semibold text-white mb-2">No Detections Found</h3><p className="text-white/70 mb-4">No TCC detections available.</p></div>}

        {!loading && !error && currentDetection && (
          <div className="bg-white/10 backdrop-blur-sm rounded-2xl border border-white/20 overflow-hidden">
            <div className="relative">
              <div className="relative bg-black/40 flex items-center justify-center min-h-[400px] md:min-h-[500px]">
                {/* Side by side: Raw Image (left) + Detection (right) */}
                <div className="flex w-full h-full">
                  {/* Raw Satellite Image */}
                  <div className="flex-1 flex flex-col items-center justify-center border-r border-white/20 p-2">
                    <span className="text-white/70 text-xs mb-2 font-medium">Raw Satellite Image</span>
                    {currentDetection.files.rawImage ? (
                      <img src={getImageUrl(currentDetection, currentDetection.files.rawImage)} alt={`Raw Satellite ${currentDetection.datetime}`} className="max-w-full max-h-[450px] object-contain cursor-pointer" onClick={() => setFullscreenImage(getImageUrl(currentDetection, currentDetection.files.rawImage!))} />
                    ) : (
                      <div className="text-white/40 text-center flex flex-col items-center justify-center h-full">
                        <CloudRain className="w-12 h-12 mb-2 opacity-50" />
                        <p className="text-sm">Raw image not available</p>
                      </div>
                    )}
                  </div>
                  {/* Detection Result Image */}
                  <div className="flex-1 flex flex-col items-center justify-center p-2">
                    <span className="text-white/70 text-xs mb-2 font-medium">TCC Detection Result</span>
                    {currentDetection.files.mapImage ? (
                      <img src={getImageUrl(currentDetection, currentDetection.files.mapImage)} alt={`TCC Detection ${currentDetection.datetime}`} className="max-w-full max-h-[450px] object-contain cursor-pointer" onClick={() => setFullscreenImage(getImageUrl(currentDetection, currentDetection.files.mapImage!))} />
                    ) : (
                      <div className="text-white/40 text-center flex flex-col items-center justify-center h-full">
                        <CloudRain className="w-12 h-12 mb-2 opacity-50" />
                        <p className="text-sm">Detection image not available</p>
                      </div>
                    )}
                  </div>
                </div>
                <button onClick={goToPrevious} className="absolute left-4 top-1/2 -translate-y-1/2 p-3 bg-black/50 hover:bg-black/70 rounded-full text-white z-10"><ChevronLeft className="w-8 h-8" /></button>
                <button onClick={goToNext} className="absolute right-4 top-1/2 -translate-y-1/2 p-3 bg-black/50 hover:bg-black/70 rounded-full text-white z-10"><ChevronRight className="w-8 h-8" /></button>
                <div className="absolute top-4 left-4 right-4 flex items-start justify-between">
                  <div className="bg-black/60 backdrop-blur-sm rounded-xl p-4">
                    <div className="flex items-center gap-3 mb-2"><Calendar className="w-5 h-5 text-white" /><span className="text-white font-bold text-lg">{currentDetection.date}</span><span className="text-white/70"></span><Clock className="w-5 h-5 text-white" /><span className="text-white font-bold text-lg">{formatTime(currentDetection.time)}</span></div>
                    <p className="text-white/70 text-sm">{currentDetection.filename}</p>
                  </div>
                  <div className="bg-black/60 backdrop-blur-sm rounded-xl px-4 py-3"><div className="flex items-center gap-2"><CloudRain className="w-5 h-5 text-purple-400" /><span className="text-white font-bold text-2xl">{currentDetection.tccCount}</span><span className="text-white/70">TCC{currentDetection.tccCount !== 1 ? 's' : ''}</span></div></div>
                </div>
                <div className="absolute bottom-4 left-1/2 -translate-x-1/2 bg-black/60 backdrop-blur-sm rounded-full px-4 py-2"><span className="text-white font-medium">{currentIndex + 1} / {allDetections.length}</span></div>
              </div>
              <div className="bg-black/30 border-t border-white/10 p-4">
                <div className="flex items-center justify-center gap-4 mb-4">
                  <button onClick={goToFirst} className="p-2 bg-white/10 hover:bg-white/20 rounded-lg text-white"><SkipBack className="w-5 h-5" /></button>
                  <button onClick={goToPrevious} className="p-2 bg-white/10 hover:bg-white/20 rounded-lg text-white"><ChevronLeft className="w-5 h-5" /></button>
                  <button onClick={togglePlayback} className={`p-4 rounded-full text-white ${isPlaying ? 'bg-red-500 hover:bg-red-600' : 'bg-green-500 hover:bg-green-600'}`}>{isPlaying ? <Pause className="w-6 h-6" /> : <Play className="w-6 h-6" />}</button>
                  <button onClick={goToNext} className="p-2 bg-white/10 hover:bg-white/20 rounded-lg text-white"><ChevronRight className="w-5 h-5" /></button>
                  <button onClick={goToLast} className="p-2 bg-white/10 hover:bg-white/20 rounded-lg text-white"><SkipForward className="w-5 h-5" /></button>
                  <div className="ml-6 flex items-center gap-2"><span className="text-white/70 text-sm">Speed:</span><select value={playbackSpeed} onChange={(e) => setPlaybackSpeed(Number(e.target.value))} className="bg-white/20 border border-white/30 rounded-lg px-2 py-1 text-white text-sm"><option value={500} className="bg-gray-800">0.5s</option><option value={1000} className="bg-gray-800">1s</option><option value={2000} className="bg-gray-800">2s</option><option value={3000} className="bg-gray-800">3s</option><option value={5000} className="bg-gray-800">5s</option></select></div>
                </div>
                <div className="relative">
                  <div className="h-2 bg-white/20 rounded-full overflow-hidden"><div className="h-full bg-gradient-to-r from-purple-500 to-pink-500 transition-all duration-300" style={{ width: `${((currentIndex + 1) / allDetections.length) * 100}%` }} /></div>
                  <div className="flex justify-between mt-2 px-1">{allDetections.length <= 20 ? allDetections.map((det, idx) => <button key={det.datetime} onClick={() => setCurrentIndex(idx)} className={`w-2 h-2 rounded-full transition-all ${idx === currentIndex ? 'bg-white scale-150' : 'bg-white/40 hover:bg-white/70'}`} title={`${det.date} ${formatTime(det.time)}`} />) : <><span className="text-white/50 text-xs">{allDetections[0]?.time && formatTime(allDetections[0].time)}</span><span className="text-white/50 text-xs">{allDetections[allDetections.length - 1]?.time && formatTime(allDetections[allDetections.length - 1].time)}</span></>}</div>
                </div>
              </div>
            </div>
            <button onClick={() => setShowDetails(!showDetails)} className="w-full flex items-center justify-center gap-2 p-3 bg-black/20 hover:bg-black/30 text-white border-t border-white/10"><span>{showDetails ? 'Hide Details' : 'Show Details'}</span>{showDetails ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}</button>
            {showDetails && (
              <div className="p-4 border-t border-white/10 bg-black/20">
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                  {currentDetection.files.rawImage && <div className="bg-gray-800/50 rounded-xl overflow-hidden"><div className="flex items-center justify-between p-3 bg-gray-700/50"><h3 className="text-white font-medium flex items-center gap-2"><CloudRain className="w-4 h-4" />Raw Satellite</h3><button onClick={() => setFullscreenImage(getImageUrl(currentDetection, currentDetection.files.rawImage!))} className="p-1.5 hover:bg-white/20 rounded-lg text-white/70"><ZoomIn className="w-4 h-4" /></button></div><div className="bg-gray-900 flex items-center justify-center p-2"><img src={getImageUrl(currentDetection, currentDetection.files.rawImage)} alt="Raw Satellite" className="max-h-[200px] object-contain cursor-pointer" onClick={() => setFullscreenImage(getImageUrl(currentDetection, currentDetection.files.rawImage!))} /></div></div>}
                  {currentDetection.files.mapImage && <div className="bg-gray-800/50 rounded-xl overflow-hidden"><div className="flex items-center justify-between p-3 bg-gray-700/50"><h3 className="text-white font-medium flex items-center gap-2"><MapPin className="w-4 h-4" />Detection Map</h3><button onClick={() => setFullscreenImage(getImageUrl(currentDetection, currentDetection.files.mapImage!))} className="p-1.5 hover:bg-white/20 rounded-lg text-white/70"><ZoomIn className="w-4 h-4" /></button></div><div className="bg-gray-900 flex items-center justify-center p-2"><img src={getImageUrl(currentDetection, currentDetection.files.mapImage)} alt="Detection Map" className="max-h-[200px] object-contain cursor-pointer" onClick={() => setFullscreenImage(getImageUrl(currentDetection, currentDetection.files.mapImage!))} /></div></div>}
                  {currentDetection.files.simpleImage && <div className="bg-gray-800/50 rounded-xl overflow-hidden"><div className="flex items-center justify-between p-3 bg-gray-700/50"><h3 className="text-white font-medium flex items-center gap-2"><Thermometer className="w-4 h-4" />Thermal View</h3><button onClick={() => setFullscreenImage(getImageUrl(currentDetection, currentDetection.files.simpleImage!))} className="p-1.5 hover:bg-white/20 rounded-lg text-white/70"><ZoomIn className="w-4 h-4" /></button></div><div className="bg-gray-900 flex items-center justify-center p-2"><img src={getImageUrl(currentDetection, currentDetection.files.simpleImage)} alt="Thermal View" className="max-h-[200px] object-contain cursor-pointer" onClick={() => setFullscreenImage(getImageUrl(currentDetection, currentDetection.files.simpleImage!))} /></div></div>}
                </div>
                <div className="flex flex-wrap gap-2">
                  {currentDetection.files.json && <a href={getImageUrl(currentDetection, currentDetection.files.json)} download className="px-4 py-2 bg-blue-500/30 hover:bg-blue-500/50 rounded-lg text-white text-sm">Download JSON</a>}
                  {currentDetection.files.csv && <a href={getImageUrl(currentDetection, currentDetection.files.csv)} download className="px-4 py-2 bg-green-500/30 hover:bg-green-500/50 rounded-lg text-white text-sm">Download CSV</a>}
                  {currentDetection.files.rawImage && <a href={getImageUrl(currentDetection, currentDetection.files.rawImage)} download className="px-4 py-2 bg-cyan-500/30 hover:bg-cyan-500/50 rounded-lg text-white text-sm">Download Raw</a>}
                  {currentDetection.files.mapImage && <a href={getImageUrl(currentDetection, currentDetection.files.mapImage)} download className="px-4 py-2 bg-purple-500/30 hover:bg-purple-500/50 rounded-lg text-white text-sm">Download Map</a>}
                  {currentDetection.files.simpleImage && <a href={getImageUrl(currentDetection, currentDetection.files.simpleImage)} download className="px-4 py-2 bg-orange-500/30 hover:bg-orange-500/50 rounded-lg text-white text-sm">Download Thermal</a>}
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      {fullscreenImage && <div className="fixed inset-0 bg-black/95 z-[60] flex items-center justify-center p-4" onClick={() => setFullscreenImage(null)}><button onClick={() => setFullscreenImage(null)} className="absolute top-4 right-4 p-3 bg-white/10 hover:bg-white/20 rounded-full text-white z-10"><X className="w-6 h-6" /></button><img src={fullscreenImage} alt="Fullscreen view" className="max-w-full max-h-full object-contain" onClick={e => e.stopPropagation()} /></div>}

      <footer className="bg-black/20 backdrop-blur-sm border-t border-white/10 mt-12"><div className="max-w-7xl mx-auto px-4 py-6 text-center"><p className="text-white/60 text-sm">CloudNatics TCC Detection System | ISRO BAH 2025 Grand Finale</p></div></footer>
    </div>
  );
}
