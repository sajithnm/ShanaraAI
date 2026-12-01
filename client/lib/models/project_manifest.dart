class ProjectSettings {
  const ProjectSettings({
    this.resolution = '1080p',
    this.fps = 24,
    this.aspectRatio = '16:9',
  });

  final String resolution;
  final int fps;
  final String aspectRatio;

  Map<String, dynamic> toJson() => {
        'resolution': resolution,
        'fps': fps,
        'aspectRatio': aspectRatio,
      };

  factory ProjectSettings.fromJson(Map<String, dynamic> json) {
    return ProjectSettings(
      resolution: json['resolution'] as String? ?? '1080p',
      fps: json['fps'] as int? ?? 30,
      aspectRatio: json['aspectRatio'] as String? ?? '16:9',
    );
  }
}

class ProjectManifest {
  ProjectManifest({
    required this.projectId,
    required this.title,
    Map<String, dynamic>? data,
  }) : data = data ?? <String, dynamic>{} {
    this.data['schemaVersion'] = 2;
    this.data['projectId'] = projectId;
    this.data['title'] = title;
    this.data['settings'] ??= ProjectSettings().toJson();
    this.data['assets'] ??= <dynamic>[];
    this.data['scenes'] ??= <dynamic>[];
    this.data['timeline'] ??= <String, dynamic>{
      'sceneOrder': <dynamic>[],
      'transitions': <dynamic>[],
      'markers': <dynamic>[],
      'tracks': <dynamic>[],
    };
  }

  final String projectId;
  String title;
  final Map<String, dynamic> data;

  ProjectSettings get settings =>
      ProjectSettings.fromJson(data['settings'] as Map<String, dynamic>);

  set settings(ProjectSettings value) {
    data['settings'] = value.toJson();
  }

  List<dynamic> get assets => data['assets'] as List<dynamic>;

  List<dynamic> get scenes => data['scenes'] as List<dynamic>;

  Map<String, dynamic> get timeline => data['timeline'] as Map<String, dynamic>;

  Map<String, dynamic> toJson() => data;

  factory ProjectManifest.fromJson(Map<String, dynamic> json) {
    final id = json['projectId'] as String;
    final title = json['title'] as String;
    return ProjectManifest(projectId: id, title: title, data: Map<String, dynamic>.from(json));
  }

  static void validate(Map<String, dynamic> json) {
    if (json['schemaVersion'] != 2) {
      throw const FormatException('schemaVersion must be 2');
    }
    if (json['projectId'] is! String || (json['projectId'] as String).isEmpty) {
      throw const FormatException('projectId must be a non-empty string');
    }
    if (json['title'] is! String || (json['title'] as String).isEmpty) {
      throw const FormatException('title must be a non-empty string');
    }
    if (json['settings'] is! Map) {
      throw const FormatException('settings must be an object');
    }
    if (json['assets'] is! List) {
      throw const FormatException('assets must be an array');
    }
    if (json['scenes'] is! List) {
      throw const FormatException('scenes must be an array');
    }
    if (json['timeline'] is! Map) {
      throw const FormatException('timeline must be an object');
    }
  }
}
