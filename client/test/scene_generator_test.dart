import 'package:flutter_test/flutter_test.dart';

import 'package:shanara_ai_studio/services/scene_generator.dart';

void main() {
  test('generates one scene per paragraph', () {
    final scenes = SceneGenerator.generate('First scene.\n\nSecond scene.');
    expect(scenes.length, 2);
    expect(scenes[0]['id'], 'scene-1');
    expect(scenes[1]['id'], 'scene-2');
    expect(scenes[0]['durationMs'], 5000);
  });

  test('falls back to sentences when there are no paragraphs', () {
    final scenes = SceneGenerator.generate('One. Two.');
    expect(scenes.length, 2);
  });

  test('returns one scene for empty input', () {
    final scenes = SceneGenerator.generate('   ');
    expect(scenes.length, 1);
  });
}
