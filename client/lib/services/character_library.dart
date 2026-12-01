import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:path_provider/path_provider.dart';

import '../models/character.dart';
import 'character_renderer.dart';

class CharacterLibrary {
  static Future<Directory> _root() async {
    final base = await getApplicationDocumentsDirectory();
    final dir = Directory('${base.path}/characters');
    if (!await dir.exists()) {
      await dir.create(recursive: true);
    }
    return dir;
  }

  static String _safeId(String input) {
    final slug = input.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), '-').replaceAll(RegExp(r'^-+|-+$'), '');
    if (slug.isNotEmpty) return slug;
    return 'character-${DateTime.now().millisecondsSinceEpoch}';
  }

  static Future<String> _uniqueId(String desired, {String? exclude}) async {
    final root = await _root();
    var candidate = _safeId(desired);
    var suffix = 1;
    while (candidate != exclude && File('${root.path}/$candidate.json').existsSync()) {
      candidate = '${_safeId(desired)}-$suffix';
      suffix++;
    }
    return candidate;
  }

  static Map<String, dynamic> _asMap(dynamic character) {
    if (character is Character) return character.toJson();
    return Map<String, dynamic>.from(character as Map<String, dynamic>);
  }

  static Future<List<Map<String, dynamic>>> list() async {
    final root = await _root();
    final result = <Map<String, dynamic>>[];
    await for (final entity in root.list()) {
      if (entity is! File || !entity.path.endsWith('.json')) continue;
      try {
        final text = await entity.readAsString();
        final json = jsonDecode(text) as Map<String, dynamic>;
        result.add(Map<String, dynamic>.from(json));
      } catch (_) {
        // Skip unreadable character files without deleting user data.
      }
    }
    result.sort((a, b) => (a['name'] as String? ?? '').compareTo(b['name'] as String? ?? ''));
    return result;
  }

  static Future<Map<String, dynamic>?> load(String id) async {
    final root = await _root();
    final file = File('${root.path}/$id.json');
    if (!await file.exists()) return null;
    final text = await file.readAsString();
    return Map<String, dynamic>.from(jsonDecode(text) as Map<String, dynamic>);
  }

  static Future<Map<String, dynamic>> save(dynamic character) async {
    final root = await _root();
    final map = _asMap(character);
    final name = map['name'] as String? ?? 'Unnamed';
    final desiredId = map['id'] as String? ?? name;
    final id = await _uniqueId(desiredId, exclude: map['id'] as String?);
    final toSave = Map<String, dynamic>.from(map);
    toSave['id'] = id;
    toSave['updatedAt'] = DateTime.now().toIso8601String();
    if (!toSave.containsKey('createdAt') || toSave['createdAt'] == null) {
      toSave['createdAt'] = DateTime.now().toIso8601String();
    }

    // Regenerate the preview image so edits are reflected.
    final model = Character.fromJson(toSave);
    final bytes = await CharacterRenderer.renderPng(model);
    final previewFile = File('${root.path}/$id.png');
    await previewFile.writeAsBytes(bytes, flush: true);
    toSave['previewPath'] = previewFile.path;
    toSave['previewUri'] = previewFile.path;
    toSave['thumbnailUri'] = previewFile.path;

    final file = File('${root.path}/$id.json');
    await file.writeAsString(jsonEncode(toSave), flush: true);
    return toSave;
  }

  static Future<void> delete(String id) async {
    final root = await _root();
    final jsonFile = File('${root.path}/$id.json');
    final pngFile = File('${root.path}/$id.png');
    if (await jsonFile.exists()) await jsonFile.delete();
    if (await pngFile.exists()) await pngFile.delete();
  }

  static Future<Map<String, dynamic>> duplicate(dynamic character, {String? newName}) async {
    final map = _asMap(character);
    final copy = Map<String, dynamic>.from(map);
    copy['id'] = '${map['id']}-copy';
    copy['name'] = newName ?? '${map['name']} Copy';
    copy.remove('previewPath');
    copy.remove('previewUri');
    copy.remove('thumbnailUri');
    return save(copy);
  }

  static Future<Uint8List> renderPreview(dynamic character) =>
      CharacterRenderer.renderPng(Character.fromJson(_asMap(character)));
}