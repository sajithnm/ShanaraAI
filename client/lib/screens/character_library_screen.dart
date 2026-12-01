import 'dart:convert';
import 'dart:io';

import 'package:file_picker/file_picker.dart';
import 'package:material_ui/material_ui.dart';

import '../models/character.dart';
import '../services/character_library.dart';
import '../widgets/character_preview.dart';
import 'character_creation_screen.dart';
import 'character_import_screen.dart';

class CharacterLibraryScreen extends StatefulWidget {
  const CharacterLibraryScreen({super.key});

  @override
  State<CharacterLibraryScreen> createState() => _CharacterLibraryScreenState();
}

class _CharacterLibraryScreenState extends State<CharacterLibraryScreen> {
  List<Character> _characters = [];
  bool _loading = true;
  String _search = '';
  String _filterType = 'all';

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final characters = await CharacterLibrary.list();
    if (!mounted) return;
    setState(() {
      _characters = characters.map(Character.fromJson).toList();
      _loading = false;
    });
  }

  List<Character> get _filtered {
    return _characters.where((c) {
      final matchesSearch = _search.isEmpty || c.name.toLowerCase().contains(_search.toLowerCase());
      final matchesType = _filterType == 'all' || c.type == _filterType;
      return matchesSearch && matchesType;
    }).toList();
  }

  Future<void> _createCharacter() async {
    final result = await Navigator.of(context).push<Character>(
      MaterialPageRoute(builder: (_) => const CharacterCreationScreen()),
    );
    if (result != null) await _load();
  }

  Future<void> _importCharacter() async {
    final result = await Navigator.of(context).push<Character>(
      MaterialPageRoute(builder: (_) => const CharacterImportScreen()),
    );
    if (result != null) await _load();
  }

  Future<void> _editCharacter(Character character) async {
    final result = character.imported
        ? await Navigator.of(context).push<Character>(
            MaterialPageRoute(builder: (_) => CharacterImportScreen(characterId: character.id)),
          )
        : await Navigator.of(context).push<Character>(
            MaterialPageRoute(builder: (_) => CharacterCreationScreen(characterId: character.id)),
          );
    if (result != null) await _load();
  }

  Future<void> _duplicateCharacter(Character character) async {
    await CharacterLibrary.duplicate(character);
    await _load();
  }

  Future<void> _deleteCharacter(Character character) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Delete character'),
        content: Text('Delete "${character.name}"? This cannot be undone.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Delete')),
        ],
      ),
    );
    if (confirmed != true) return;
    await CharacterLibrary.delete(character.id);
    await _load();
  }

  Future<void> _exportCharacter(Character character) async {
    final path = await FilePicker.saveFile(
      dialogTitle: 'Export character',
      fileName: '${character.id}.json',
      bytes: utf8.encode(jsonEncode(character.toJson())),
    );
    if (path == null) return;
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Exported to $path')));
  }

  Widget _preview(Character character, {double size = 120}) {
    final previewPath = character.previewPath;
    if (previewPath != null && previewPath.isNotEmpty && File(previewPath).existsSync()) {
      return Image.file(
        File(previewPath),
        fit: BoxFit.contain,
        errorBuilder: (context, error, stackTrace) => CharacterPreview(character: character, size: size),
      );
    }
    if (character.imported && character.imagePath != null && File(character.imagePath!).existsSync()) {
      return Image.file(
        File(character.imagePath!),
        fit: BoxFit.contain,
        errorBuilder: (context, error, stackTrace) => const Icon(Icons.broken_image),
      );
    }
    return CharacterPreview(character: character, size: size);
  }

  Future<void> _showDetails(Character character) async {
    await showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(character.name),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              SizedBox(height: 180, child: _preview(character, size: 180)),
              const SizedBox(height: 8),
              Text('Type: ${character.type}'),
              Text('Style: ${character.style}'),
              Text('Hair: ${character.hairStyle}'),
              Text('Face: ${character.faceShape}'),
              Text('Clothing: ${character.clothingStyle}'),
              Text('Skin: ${character.skinColor}'),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Close')),
          FilledButton(onPressed: () {
            Navigator.pop(context);
            _editCharacter(character);
          }, child: const Text('Edit')),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Character Studio')),
      floatingActionButton: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          FloatingActionButton.small(
            heroTag: 'import',
            onPressed: _importCharacter,
            child: const Icon(Icons.photo_library),
          ),
          const SizedBox(height: 8),
          FloatingActionButton(
            heroTag: 'create',
            onPressed: _createCharacter,
            child: const Icon(Icons.add),
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : Column(
              children: [
                Padding(
                  padding: const EdgeInsets.all(8),
                  child: Row(
                    children: [
                      Expanded(
                        child: TextField(
                          decoration: const InputDecoration(labelText: 'Search', prefixIcon: Icon(Icons.search)),
                          onChanged: (v) => setState(() => _search = v),
                        ),
                      ),
                      const SizedBox(width: 8),
                      DropdownButton<String>(
                        value: _filterType,
                        items: const <String>['all', 'child', 'adult', 'lady', 'teen', 'elder']
                            .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                            .toList(),
                        onChanged: (v) {
                          if (v == null) return;
                          setState(() => _filterType = v);
                        },
                      ),
                    ],
                  ),
                ),
                Expanded(
                  child: _filtered.isEmpty
                      ? const Center(child: Text('No characters yet. Create or import one to begin.'))
                      : GridView.builder(
                          padding: const EdgeInsets.all(12),
                          gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                            crossAxisCount: 2,
                            childAspectRatio: 0.78,
                            crossAxisSpacing: 12,
                            mainAxisSpacing: 12,
                          ),
                          itemCount: _filtered.length,
                          itemBuilder: (context, index) {
                            final character = _filtered[index];
                            return GestureDetector(
                              onTap: () => _showDetails(character),
                              child: Card(
                                child: Padding(
                                  padding: const EdgeInsets.all(8),
                                  child: Column(
                                    children: [
                                      Expanded(child: _preview(character)),
                                      Text(character.name, style: Theme.of(context).textTheme.titleSmall, overflow: TextOverflow.ellipsis),
                                      Text(character.type, style: Theme.of(context).textTheme.bodySmall),
                                      Row(
                                        mainAxisAlignment: MainAxisAlignment.center,
                                        children: [
                                          IconButton(icon: const Icon(Icons.edit), onPressed: () => _editCharacter(character)),
                                          IconButton(icon: const Icon(Icons.copy), onPressed: () => _duplicateCharacter(character)),
                                          IconButton(icon: const Icon(Icons.download), onPressed: () => _exportCharacter(character)),
                                          IconButton(icon: const Icon(Icons.delete_outline), onPressed: () => _deleteCharacter(character)),
                                        ],
                                      ),
                                    ],
                                  ),
                                ),
                              ),
                            );
                          },
                        ),
                ),
              ],
            ),
    );
  }
}