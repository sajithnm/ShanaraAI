/// Deterministic helpers for turning a story/script into manifest scenes.
class SceneGenerator {
  static List<Map<String, dynamic>> generate(
    String story, {
    int startIndex = 0,
    List<dynamic> characters = const <dynamic>[],
  }) {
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
    String lastCharacter = characters.isNotEmpty ? (characters.first['name']?.toString() ?? 'Narrator') : 'Narrator';
    final knownNames = characters
        .map((c) => c is Map ? (c['name']?.toString() ?? '') : c.toString())
        .where((n) => n.trim().isNotEmpty)
        .toList();

    for (var i = 0; i < source.length; i++) {
      final text = source[i].trim();
      if (text.isEmpty) continue;
      final sceneNumber = startIndex + scenes.length + 1;
      final detected = _detectCharacters(text, knownNames);
      final knownDetected = detected.where((name) => knownNames.contains(name)).toList();
      if (knownDetected.isNotEmpty) {
        lastCharacter = knownDetected.first;
      }
      String primary = lastCharacter;
      if (text.toLowerCase().contains('the end')) {
        primary = 'Narrator';
      } else if (knownDetected.isNotEmpty) {
        primary = knownDetected.first;
      } else if (detected.isNotEmpty && !const <String>{'She', 'He', 'They', 'Her', 'His', 'The', 'One', 'Suddenly', 'Wow', 'Oh', 'End'}.contains(detected.first)) {
        primary = detected.first;
        lastCharacter = primary;
      }
      final quoted = _extractQuoted(text);
      final speaker = quoted.isNotEmpty ? _detectSpeaker(text, detected, lastCharacter) : null;
      final dialogue = quoted.isNotEmpty ? quoted : text;
      final action = _inferAction(text);
      final expression = _inferExpression(text);
      final background = _inferBackground(text);
      final duration = _estimateDuration(dialogue);
      final charProfile = _matchCharacter(primary, characters);

      scenes.add(<String, dynamic>{
        'id': 'scene-$sceneNumber',
        'name': 'Scene $sceneNumber',
        'title': 'Scene $sceneNumber',
        'visualDescription': text,
        'character': primary,
        'characterId': charProfile?['id'],
        'characterProfile': charProfile,
        'characters': detected.isNotEmpty ? detected : <String>[primary],
        'action': action,
        'expression': expression,
        'background': background,
        'backgroundPrompt': background,
        'cameraPreset': 'medium',
        'transitionType': 'cut',
        'dialogue': dialogue,
        'speaker': speaker ?? primary,
        'isNarration': quoted.isEmpty,
        'durationMs': duration,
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
            'text': dialogue,
            'startMs': 0,
            'endMs': duration,
            'position': 'bottom',
            'style': 'default',
          }
        ],
        'transitionOut': <String, dynamic>{'type': 'cut', 'durationMs': 0},
        'storyText': text,
      });
    }

    if (scenes.isEmpty) {
      scenes.add(<String, dynamic>{
        'id': 'scene-1',
        'name': 'Scene 1',
        'title': 'Scene 1',
        'visualDescription': story.trim(),
        'character': 'Narrator',
        'action': 'Narrate the scene',
        'expression': 'neutral',
        'background': 'Generated story background',
        'backgroundPrompt': story.trim(),
        'cameraPreset': 'medium',
        'transitionType': 'cut',
        'dialogue': story.trim(),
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
            'id': 'subtitle-scene-1',
            'kind': 'subtitle',
            'text': story.trim(),
            'startMs': 0,
            'endMs': 5000,
            'position': 'bottom',
            'style': 'default',
          }
        ],
        'transitionOut': <String, dynamic>{'type': 'cut', 'durationMs': 0},
        'storyText': story.trim(),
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

  static List<String> _detectCharacters(String text, List<String> knownNames) {
    final found = <String>[];
    for (final name in knownNames) {
      if (name.trim().isEmpty) continue;
      if (RegExp('\\b${RegExp.escape(name)}\\b').hasMatch(text)) {
        found.add(name);
      }
    }
    if (found.isEmpty) {
      final matches = RegExp(r'\b[A-Z][a-z]{2,}\b').allMatches(text);
      for (final m in matches) {
        final word = m.group(0)!;
        if (!const <String>{'The', 'One', 'Suddenly', 'Her', 'They', 'Wow', 'Oh'}.contains(word)) {
          found.add(word);
        }
      }
    }
    return found.toSet().toList();
  }

  static String _detectSpeaker(String text, List<String> detected, String fallback) {
    final saysMatch = RegExp(r'says\s+([A-Z][a-z]+)').firstMatch(text);
    if (saysMatch != null) return saysMatch.group(1)!;
    if (detected.isNotEmpty) return detected.first;
    return fallback;
  }

  static String _extractQuoted(String text) {
    final matches = RegExp(r'"([^"]+)"').allMatches(text);
    return matches.map((m) => m.group(1)!).join(' ');
  }

  static String _inferAction(String text) {
    final lower = text.toLowerCase();
    for (final entry in _actionMap.entries) {
      for (final keyword in entry.value) {
        if (lower.contains(keyword)) return entry.key;
      }
    }
    return 'idle';
  }

  static Map<String, List<String>> get _actionMap => const <String, List<String>>{
        'jump': <String>['jump', 'jumps', 'jumped', 'leap'],
        'dance': <String>['play', 'plays', 'played', 'dance', 'dances', 'happy', 'happily'],
        'walk': <String>['walk', 'walks', 'go', 'goes', 'find', 'finds', 'help', 'helps', 'rolls', 'roll', 'sees'],
        'wave': <String>['wave', 'waves', 'hello', 'hi', 'thank'],
        'run': <String>['run', 'runs', 'ran', 'chase', 'chases'],
      };

  static String _inferExpression(String text) {
    final lower = text.toLowerCase();
    if (lower.contains('happy') || lower.contains('play') || lower.contains('thank')) return 'happy';
    if (lower.contains('no!') || lower.contains('oh no') || lower.contains('sad')) return 'sad';
    if (lower.contains('wow') || lower.contains('!')) return 'surprised';
    if (lower.contains('angry')) return 'anger';
    return 'neutral';
  }

  static String _inferBackground(String text) {
    final lower = text.toLowerCase();
    if (lower.contains('sunny') || lower.contains('garden')) return 'sunny garden';
    if (lower.contains('ball') || lower.contains('park')) return 'green park';
    if (lower.contains('forest')) return 'forest path';
    if (lower.contains('beach')) return 'sunny beach';
    if (lower.contains('school')) return 'school playground';
    if (lower.contains('house') || lower.contains('room')) return 'cozy room';
    return 'colorful cartoon scene';
  }

  static int _estimateDuration(String dialogue) {
    final words = dialogue.split(RegExp(r'\s+')).where((w) => w.isNotEmpty).length;
    if (words <= 12) return 5000;
    return (5000 + (words - 12) * 250).clamp(5000, 12000);
  }

  static Map<String, dynamic>? _matchCharacter(String name, List<dynamic> characters) {
    for (final c in characters) {
      if (c is Map) {
        final cname = c['name']?.toString();
        if (cname != null && cname.toLowerCase() == name.toLowerCase()) {
          return Map<String, dynamic>.from(c);
        }
        if (c['id']?.toString().toLowerCase() == name.toLowerCase()) {
          return Map<String, dynamic>.from(c);
        }
      }
    }
    return null;
  }
}