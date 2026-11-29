import 'dart:convert';
import 'dart:io';

import 'package:path_provider/path_provider.dart';

class CharacterLibrary {
  static Future<Directory> _root() async {
    final base = await getApplicationDocumentsDirectory();
    final dir = Directory('${base.path}/characters');
    if (!await dir.exists()) {
      await dir.create(recursive: true);
    }
    return dir;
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
      } catch (_) {}
    }
    result.sort((a, b) => (a['name'] as String? ?? '').compareTo(b['name'] as String? ?? ''));
    return result;
  }

  static Future<void> save(Map<String, dynamic> character) async {
    final root = await _root();
    final id = character['id'] as String;
    final file = File('${root.path}/$id.json');
    await file.writeAsString(jsonEncode(character), flush: true);
  }

  static Future<void> delete(String id) async {
    final root = await _root();
    final file = File('${root.path}/$id.json');
    if (await file.exists()) {
      await file.delete();
    }
  }
}
