import 'package:flutter_test/flutter_test.dart';

import 'package:shanara_ai_studio/services/scene_generator.dart';

void main() {
  test('generates one scene per paragraph with full metadata', () {
    final scenes = SceneGenerator.generate('First scene.\n\nSecond scene.');
    expect(scenes.length, 2);
    for (final scene in scenes) {
      expect(scene['title'], isNotNull);
      expect(scene['visualDescription'], isNotNull);
      expect(scene['character'], isNotNull);
      expect(scene['action'], isNotNull);
      expect(scene['background'], isNotNull);
      expect(scene['dialogue'], isNotNull);
      expect(scene['durationMs'], 5000);
    }
    expect(scenes[0]['id'], 'scene-1');
    expect(scenes[1]['id'], 'scene-2');
  });

  test('falls back to sentences when there are no paragraphs', () {
    final scenes = SceneGenerator.generate('One. Two.');
    expect(scenes.length, 2);
    expect(scenes[0]['dialogue'], 'One.');
    expect(scenes[1]['dialogue'], 'Two.');
  });

  test('returns one scene for empty input', () {
    final scenes = SceneGenerator.generate('   ');
    expect(scenes.length, 1);
    expect(scenes[0]['title'], 'Scene 1');
  });
}
