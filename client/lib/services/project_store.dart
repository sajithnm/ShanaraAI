import 'dart:convert';
import 'dart:io';
import 'dart:math';

import 'package:path_provider/path_provider.dart';

import '../models/project_manifest.dart';

class ProjectStore {
  Future<Directory> _root() async {
    final base = await getApplicationDocumentsDirectory();
    final dir = Directory('${base.path}/projects');
    if (!await dir.exists()) {
      await dir.create(recursive: true);
    }
    return dir;
  }

  String _newId() {
    final random = Random.secure().nextInt(0x7fffffff);
    return '${DateTime.now().microsecondsSinceEpoch.toRadixString(36)}-$random';
  }

  Future<List<ProjectManifest>> listProjects() async {
    final root = await _root();
    final projects = <ProjectManifest>[];
    await for (final entity in root.list()) {
      if (entity is! File || !entity.path.endsWith('manifest.json')) {
        continue;
      }
      try {
        final text = await entity.readAsString();
        final json = jsonDecode(text) as Map<String, dynamic>;
        ProjectManifest.validate(json);
        projects.add(ProjectManifest.fromJson(json));
      } catch (_) {
        // Skip unreadable or invalid project files without deleting user data.
      }
    }
    projects.sort((a, b) => a.title.compareTo(b.title));
    return projects;
  }

  Future<ProjectManifest> createProject(String title) async {
    final trimmed = title.trim();
    if (trimmed.isEmpty) {
      throw ArgumentError('title must be a non-empty string');
    }
    final root = await _root();
    String id;
    Directory projectDir;
    do {
      id = _newId();
      projectDir = Directory('${root.path}/$id');
    } while (await projectDir.exists());

    await projectDir.create(recursive: true);
    final manifest = ProjectManifest(projectId: id, title: trimmed);
    await _writeManifest(projectDir, manifest);
    return manifest;
  }

  Future<ProjectManifest> loadProject(String projectId) async {
    final file = await _manifestFile(projectId);
    if (!await file.exists()) {
      throw FileSystemException('project not found', projectId);
    }
    final text = await file.readAsString();
    final json = jsonDecode(text) as Map<String, dynamic>;
    ProjectManifest.validate(json);
    if (json['projectId'] != projectId) {
      throw const FormatException('manifest projectId does not match project directory');
    }
    return ProjectManifest.fromJson(json);
  }

  Future<void> saveProject(ProjectManifest manifest) async {
    ProjectManifest.validate(manifest.toJson());
    final projectDir = await _projectDir(manifest.projectId);
    if (!await projectDir.exists()) {
      await projectDir.create(recursive: true);
    }
    await _writeManifest(projectDir, manifest);
  }

  Future<void> deleteProject(String projectId) async {
    final projectDir = await _projectDir(projectId);
    if (!await projectDir.exists()) {
      throw FileSystemException('project not found', projectId);
    }
    await projectDir.delete(recursive: true);
  }

  Future<Directory> _projectDir(String projectId) async {
    final root = await _root();
    return Directory('${root.path}/$projectId');
  }

  Future<File> _manifestFile(String projectId) async {
    final dir = await _projectDir(projectId);
    return File('${dir.path}/manifest.json');
  }

  Future<void> _writeManifest(Directory projectDir, ProjectManifest manifest) async {
    final file = File('${projectDir.path}/manifest.json');
    final temp = File('${projectDir.path}/.manifest.json.tmp');
    await temp.writeAsString(jsonEncode(manifest.toJson()), flush: true);
    if (await file.exists()) {
      await file.delete();
    }
    await temp.rename(file.path);
  }
}
