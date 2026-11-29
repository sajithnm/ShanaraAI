import 'package:flutter_test/flutter_test.dart';

import 'package:shanara_ai_studio/models/project_manifest.dart';

void main() {
  test('creates a valid v2 manifest', () {
    final manifest = ProjectManifest(projectId: 'project-1', title: 'Demo');
    final json = manifest.toJson();

    expect(json['schemaVersion'], 2);
    expect(json['projectId'], 'project-1');
    expect(json['title'], 'Demo');
    expect(json['settings']['resolution'], '1080p');
    expect(json['assets'], isEmpty);
    expect(json['scenes'], isEmpty);
    expect(json['timeline']['sceneOrder'], isEmpty);
  });

  test('validates required manifest fields', () {
    expect(
      () => ProjectManifest.validate(<String, dynamic>{
        'schemaVersion': 1,
        'projectId': 'project-1',
        'title': 'Demo',
        'settings': <String, dynamic>{},
        'assets': <dynamic>[],
        'scenes': <dynamic>[],
        'timeline': <String, dynamic>{},
      }),
      throwsA(isA<FormatException>()),
    );
  });

  test('round trips JSON', () {
    final manifest = ProjectManifest(projectId: 'project-1', title: 'Demo');
    final restored = ProjectManifest.fromJson(manifest.toJson());
    expect(restored.projectId, 'project-1');
    expect(restored.title, 'Demo');
    expect(restored.toJson()['schemaVersion'], 2);
  });
}
