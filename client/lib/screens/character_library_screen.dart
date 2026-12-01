import 'package:material_ui/material_ui.dart';

import '../models/character.dart';
import '../services/character_library.dart';
import '../widgets/character_preview.dart';
import 'character_creation_screen.dart';

class CharacterLibraryScreen extends StatefulWidget {
  const CharacterLibraryScreen({super.key});

  @override
  State<CharacterLibraryScreen> createState() => _CharacterLibraryScreenState();
}

class _CharacterLibraryScreenState extends State<CharacterLibraryScreen> {
  List<Character> _characters = [];
  bool _loading = true;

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

  Future<void> _createCharacter() async {
    final result = await Navigator.of(context).push<Character>(
      MaterialPageRoute(builder: (_) => const CharacterCreationScreen()),
    );
    if (result != null) await _load();
  }

  Future<void> _editCharacter(Character character) async {
    final result = await Navigator.of(context).push<Character>(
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

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Character Studio')),
      floatingActionButton: FloatingActionButton(
        onPressed: _createCharacter,
        child: const Icon(Icons.add),
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _characters.isEmpty
              ? const Center(child: Text('No characters yet. Create one to begin.'))
              : GridView.builder(
                  padding: const EdgeInsets.all(12),
                  gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                    crossAxisCount: 2,
                    childAspectRatio: 0.78,
                    crossAxisSpacing: 12,
                    mainAxisSpacing: 12,
                  ),
                  itemCount: _characters.length,
                  itemBuilder: (context, index) {
                    final character = _characters[index];
                    return Card(
                      child: Padding(
                        padding: const EdgeInsets.all(8),
                        child: Column(
                          children: [
                            Expanded(child: CharacterPreview(character: character, size: 120)),
                            Text(character.name, style: Theme.of(context).textTheme.titleSmall, overflow: TextOverflow.ellipsis),
                            Text(character.type, style: Theme.of(context).textTheme.bodySmall),
                            Row(
                              mainAxisAlignment: MainAxisAlignment.center,
                              children: [
                                IconButton(icon: const Icon(Icons.edit), onPressed: () => _editCharacter(character)),
                                IconButton(icon: const Icon(Icons.copy), onPressed: () => _duplicateCharacter(character)),
                                IconButton(icon: const Icon(Icons.delete_outline), onPressed: () => _deleteCharacter(character)),
                              ],
                            ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
    );
  }
}