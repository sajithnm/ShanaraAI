
import 'package:material_ui/material_ui.dart';

import '../services/character_library.dart';

class CharacterLibraryScreen extends StatefulWidget {
  const CharacterLibraryScreen({super.key});

  @override
  State<CharacterLibraryScreen> createState() => _CharacterLibraryScreenState();
}

class _CharacterLibraryScreenState extends State<CharacterLibraryScreen> {
  List<Map<String, dynamic>> _characters = [];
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
      _characters = characters;
      _loading = false;
    });
  }

  Future<void> _createCharacter() async {
    final nameController = TextEditingController();
    final skinController = TextEditingController(text: '#fde68a');
    final shirtController = TextEditingController(text: '#6366f1');
    final pantsController = TextEditingController(text: '#1e40af');
    final result = await showDialog<Map<String, dynamic>>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('New character'),
        content: SingleChildScrollView(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              TextField(controller: nameController, decoration: const InputDecoration(labelText: 'Name')),
              TextField(controller: skinController, decoration: const InputDecoration(labelText: 'Skin color')),
              TextField(controller: shirtController, decoration: const InputDecoration(labelText: 'Shirt color')),
              TextField(controller: pantsController, decoration: const InputDecoration(labelText: 'Pants color')),
            ],
          ),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
          FilledButton(
            onPressed: () {
              final name = nameController.text.trim();
              if (name.isEmpty) return;
              final id = name.toLowerCase().replaceAll(RegExp(r'[^a-z0-9]+'), '-');
              Navigator.pop(context, <String, dynamic>{
                'id': id.isEmpty ? 'character-${DateTime.now().millisecondsSinceEpoch}' : id,
                'name': name,
                'skinColor': skinController.text.trim(),
                'shirtColor': shirtController.text.trim(),
                'pantsColor': pantsController.text.trim(),
                'eyeColor': '#111827',
                'mouthColor': '#7f1d1d',
              });
            },
            child: const Text('Create'),
          ),
        ],
      ),
    );
    if (result == null) return;
    await CharacterLibrary.save(result);
    await _load();
  }

  Future<void> _delete(Map<String, dynamic> character) async {
    await CharacterLibrary.delete(character['id'] as String);
    await _load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Character Library')),
      floatingActionButton: FloatingActionButton(
        onPressed: _createCharacter,
        child: const Icon(Icons.add),
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _characters.isEmpty
              ? const Center(child: Text('No characters yet. Create one to begin.'))
              : ListView.builder(
                  itemCount: _characters.length,
                  itemBuilder: (context, index) {
                    final character = _characters[index];
                    return ListTile(
                      title: Text(character['name'] as String? ?? 'Unnamed'),
                      subtitle: Text(character['id'] as String? ?? ''),
                      trailing: IconButton(
                        icon: const Icon(Icons.delete_outline),
                        onPressed: () => _delete(character),
                      ),
                    );
                  },
                ),
    );
  }
}
