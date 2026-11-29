import 'package:material_ui/material_ui.dart';

import '../models/project_manifest.dart';
import '../services/project_store.dart';
import 'project_editor_screen.dart';
import 'character_library_screen.dart';

class ProjectListScreen extends StatefulWidget {
  const ProjectListScreen({super.key});

  @override
  State<ProjectListScreen> createState() => _ProjectListScreenState();
}

class _ProjectListScreenState extends State<ProjectListScreen> {
  final ProjectStore _store = ProjectStore();
  List<ProjectManifest> _projects = [];
  bool _loading = true;
  String? _error;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final projects = await _store.listProjects();
      if (!mounted) return;
      setState(() {
        _projects = projects;
        _loading = false;
      });
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.toString();
        _loading = false;
      });
    }
  }

  Future<void> _createProject() async {
    final title = await _promptTitle();
    if (title == null || title.trim().isEmpty) return;
    try {
      final project = await _store.createProject(title.trim());
      await _openEditor(project);
    } catch (error) {
      _showError(error.toString());
    }
  }

  Future<void> _openEditor(ProjectManifest project) async {
    await Navigator.of(context).push(
      MaterialPageRoute(
        builder: (_) => ProjectEditorScreen(projectId: project.projectId),
      ),
    );
    await _load();
  }

  Future<String?> _promptTitle() async {
    final controller = TextEditingController();
    return showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('New project'),
        content: TextField(
          controller: controller,
          decoration: const InputDecoration(labelText: 'Project title'),
          autofocus: true,
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, controller.text), child: const Text('Create')),
        ],
      ),
    );
  }

  Future<void> _deleteProject(ProjectManifest project) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Delete project'),
        content: Text('Delete "${project.title}"? This cannot be undone.'),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(context, true), child: const Text('Delete')),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      await _store.deleteProject(project.projectId);
      await _load();
    } catch (error) {
      _showError(error.toString());
    }
  }

  void _showError(String message) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Shanara AI Studio'),
        actions: [
          IconButton(
            icon: const Icon(Icons.people),
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute(builder: (_) => const CharacterLibraryScreen()),
            ),
          ),
        ],
      ),
      floatingActionButton: FloatingActionButton(
        onPressed: _createProject,
        child: const Icon(Icons.add),
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Text(_error!))
              : _projects.isEmpty
                  ? const Center(child: Text('No projects yet. Create one to begin.'))
                  : ListView.builder(
                      itemCount: _projects.length,
                      itemBuilder: (context, index) {
                        final project = _projects[index];
                        return ListTile(
                          title: Text(project.title),
                          subtitle: Text(project.projectId),
                          onTap: () => _openEditor(project),
                          trailing: IconButton(
                            icon: const Icon(Icons.delete_outline),
                            onPressed: () => _deleteProject(project),
                          ),
                        );
                      },
                    ),
    );
  }
}
