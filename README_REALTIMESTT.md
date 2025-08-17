# RealtimeSTT Implementation for Audio Translation

This implementation replaces the custom audio buffer management in app3.py with the RealtimeSTT library, which provides built-in voice activity detection and efficient buffer management.

## Problem Addressed

The original implementation in `app3.py` suffered from audio buffer overflow issues:
- The buffer grew continuously during transcription processing
- Transcription took longer than real-time (8+ seconds for 3s audio)
- The buffer lock was held during the entire transcription process
- Only portions of the buffer were removed after processing

## Key Improvements

- **Efficient Buffer Management**: RealtimeSTT handles audio buffering automatically
- **Voice Activity Detection**: Only processes actual speech, reducing unnecessary computation
- **Memory Monitoring**: Tracks memory usage to identify potential leaks
- **Performance Metrics**: Logs processing time ratios to evaluate real-time capabilities
- **Comparison Logging**: Optional file logging for performance comparisons

## Installation

1. Ensure all required dependencies are installed:
```
pip install -r requirements3.txt
```

2. If not already installed, this will include the RealtimeSTT library and psutil for memory monitoring.

## Usage

Run the RealtimeSTT implementation:
```
python main3_realtimestt.py
```

For performance comparison logging:
```
python main3_realtimestt.py --log-comparison
```

## Configuration

The RealtimeSTT parameters are configured in `src3/app3_realtimestt.py` and can be adjusted:

- `vad_mode`: Voice activity detection aggressiveness (0-3)
- `silence_duration`: Seconds of silence to trigger end of speech
- `speaking_threshold`: Fraction of frames needed to classify as speaking
- `energy_threshold`: Energy level for speech detection
- `phrase_length`: Minimum length of phrase to start recognition
- `use_dynamic_energy`: Dynamically adjust energy threshold
- `buffer_size`: Size of the audio buffer

## Comparing with Original Implementation

To compare with the original implementation:

1. Run the original implementation and observe CPU/memory usage:
```
python main3.py
```

2. Run the RealtimeSTT implementation with comparison logging:
```
python main3_realtimestt.py --log-comparison
```

3. Check the logs for memory usage and processing time metrics

## Expected Results

The RealtimeSTT implementation should show:
- More stable memory usage (no continuous growth)
- Lower overall memory footprint
- More consistent processing times
- No audio buffer overflow warnings
- Better voice detection with fewer false positives