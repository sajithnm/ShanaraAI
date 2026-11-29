import 'package:flutter_test/flutter_test.dart';

import 'package:shanara_ai_studio/services/scene_generator.dart';

void main() {
  const requiredFields = <String>[
    'title',
    'visualDescription',
    'character',
    'action',
    'background',
    'dialogue',
    'durationMs',
  ];

  test('generates one scene per paragraph with complete metadata', () {
    final scenes = SceneGenerator.generate(
      'Mimi found a rainbow.\n\nShe followed it into the forest.\n\nThe rainbow led to a hidden castle.',
    );
    expect(scenes.length, 3);
    for (var i = 0; i < scenes.length; i++) {
      for (final field in requiredFields) {
        expect(scenes[i][field], isNotNull, reason: 'scene $i missing $field');
      }
      expect(scenes[i]['id'], 'scene-${i + 1}');
      expect(scenes[i]['durationMs'], 5000);
    }
    expect(scenes[0]['dialogue'], 'Mimi found a rainbow.');
    expect(scenes[1]['dialogue'], 'She followed it into the forest.');
    expect(scenes[2]['dialogue'], 'The rainbow led to a hidden castle.');
  });

  test('falls back to sentence parsing for a single paragraph', () {
    final scenes = SceneGenerator.generate('Mimi waved. The rainbow shimmered. Everyone cheered.');
    expect(scenes.length, 3);
    expect(scenes[0]['visualDescription'], 'Mimi waved.');
    expect(scenes[1]['visualDescription'], 'The rainbow shimmered.');
    expect(scenes[2]['visualDescription'], 'Everyone cheered.');
  });

  test('handles mixed punctuation and trailing text', () {
    final scenes = SceneGenerator.generate('Hello! How are you? I am fine.');
    expect(scenes.length, 3);
    expect(scenes[0]['dialogue'], 'Hello!');
    expect(scenes[1]['dialogue'], 'How are you?');
    expect(scenes[2]['dialogue'], 'I am fine.');
  });

  test('returns one scene for empty input', () {
    final scenes = SceneGenerator.generate('   ');
    expect(scenes.length, 1);
    expect(scenes[0]['title'], 'Scene 1');
    expect(scenes[0]['character'], isNotNull);
  });

  test('generated scene metadata can be updated without losing other fields', () {
    final scenes = SceneGenerator.generate('Mimi waved.');
    final scene = Map<String, dynamic>.from(scenes.single);
    scene['title'] = 'Rainbow Arrival';
    scene['visualDescription'] = 'Mimi waves at the rainbow.';
    scene['character'] = 'Mimi';
    scene['action'] = 'Wave';
    scene['background'] = 'Rainbow field';
    scene['dialogue'] = 'Hello rainbow!';
    scene['durationMs'] = 7000;

    expect(scene['title'], 'Rainbow Arrival');
    expect(scene['visualDescription'], 'Mimi waves at the rainbow.');
    expect(scene['character'], 'Mimi');
    expect(scene['action'], 'Wave');
    expect(scene['background'], 'Rainbow field');
    expect(scene['dialogue'], 'Hello rainbow!');
    expect(scene['durationMs'], 7000);
    expect(scene['id'], 'scene-1');
  });
}
