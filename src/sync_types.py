from typing import Literal, Optional, TypedDict


Quantize_Dict = TypedDict('Quantize_Dict', {'start':float,'BPM':int,'quantization':int})

Lyric_Settings = TypedDict('Lyric_Settings', {
    'BPM': Optional[list[Quantize_Dict]],
    'read_direction': Optional[Literal['lt','lb','rt','rb','tl','tr','bl','br']],
    'country': str,
    'filename': Optional[str],
    'title': Optional[str],
    'artist': Optional[str],
    'song_length': Optional[float],
})