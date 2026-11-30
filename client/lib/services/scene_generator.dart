/// Deterministic helpers for turning a story/script into manifest scenes.
class SceneGenerator {
  static List<Map<String, dynamic>> generate(String story, {int startIndex = 0}) {
    final paragraphs = story
        .split(RegExp(r'\n\s*\n'))
        .map((part) => part.trim())
        .where((part) => part.isNotEmpty)
        .toList();

    final units = paragraphs.length > 1
        ? paragraphs
        : _splitSentences(story);

    final source = units.isNotEmpty ? units : <String>[story.trim()];
    final scenes = <Map<String, dynamic>>[];

    for (var i = 0; i < source.length; i++) {
      final text = source[i];
      final sceneNumber = startIndex + i + 1;
      scenes.add(<String, dynamic>{
        'id': 'scene-$sceneNumber',
        'name': 'Scene $sceneNumber',
        'title': 'Scene $sceneNumber',
        'visualDescription': text,
        'character': 'Narrator',
        'action': 'Narrate the scene',
        'expression': 'happy',
        'background': 'Generated story background',
        'backgroundPrompt': text,
        'cameraPreset': 'medium',
        'transitionType': 'cut',
        'dialogue': text,
        'durationMs': 5000,
        'backgroundAssetId': null,
        'lightingPreset': 'studio',
        'camera': <String, dynamic>{
          'preset': 'medium',
          'position': <double>[0, 0, 5],
          'target': <double>[0, 0, 0],
        },
        'entities': <dynamic>[],
        'audioTracks': <dynamic>[],
        'textTracks': <dynamic>[
          <String, dynamic>{
            'id': 'subtitle-$sceneNumber',
            'kind': 'subtitle',
            'text': text,
            'startMs': 0,
            'endMs': 5000,
            'position': 'bottom',
            'style': 'default',
          }
        ],
        'transitionOut': <String, dynamic>{'type': 'cut', 'durationMs': 0},
        'storyText': text,
      });
    }

    return scenes;
  }

  static List<String> _splitSentences(String text) {
    final result = <String>[];
    final buffer = StringBuffer();
    for (var i = 0; i < text.length; i++) {
      final char = text[i];
      buffer.write(char);
      if ((char == '.' || char == '!' || char == '?') &&
          i + 1 < text.length &&
          text[i + 1] == ' ') {
        final sentence = buffer.toString().trim();
        if (sentence.isNotEmpty) {
          result.add(sentence);
        }
        buffer.clear();
        i++; // Skip the following space.
      }
    }
    final remaining = buffer.toString().trim();
    if (remaining.isNotEmpty) {
      result.add(remaining);
    }
    return result.isNotEmpty ? result : <String>[text.trim()];
  }
}
