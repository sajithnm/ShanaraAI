import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:material_ui/material_ui.dart';
import 'package:file_picker/file_picker.dart';
import 'package:path_provider/path_provider.dart';
import 'package:video_player/video_player.dart';

import '../models/character.dart';
import '../models/project_manifest.dart';
import '../services/character_library.dart';
import '../services/project_store.dart';
import '../services/share_service.dart';

class VideoStudioScreen extends StatefulWidget {
  const VideoStudioScreen({required this.projectId, super.key});

  final String projectId;

  @override
  State<VideoStudioScreen> createState() => _VideoStudioScreenState();
}

class _VideoStudioScreenState extends State<VideoStudioScreen> {
  final ProjectStore _store = ProjectStore();
  ProjectManifest? _project;
  List<Character> _characters = [];
  bool _loading = true;
  String? _error;
  VideoPlayerController? _videoController;
  File? _videoFile;
  bool _rendering = false;
  String? _renderError;
  int _selectedScene = 0;
  Timer? _autosaveTimer;
  final TextEditingController _backendUrlController =
      TextEditingController(text: 'http://127.0.0.1:8000/render');

  final TextEditingController _titleController = TextEditingController();
  final TextEditingController _storyController = TextEditingController();
  final TextEditingController _dialogueController = TextEditingController();
  final TextEditingController _durationController = TextEditingController();
  final TextEditingController _backgroundController = TextEditingController();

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
      final project = await _store.loadProject(widget.projectId);
      final chars = await CharacterLibrary.list();
      _titleController.text = project.title;
      _storyController.text = (project.data['story'] as String?) ?? '';
      final videoPath = project.data['renderedVideoPath'] as String?;
      if (videoPath != null && File(videoPath).existsSync()) {
        _videoFile = File(videoPath);
        _videoController?.dispose();
        final controller = VideoPlayerController.file(_videoFile!);
        await controller.initialize();
        _videoController = controller;
      }
      if (!mounted) return;
      setState(() {
        _project = project;
        _characters = chars.map(Character.fromJson).toList();
        _loading = false;
      });
      _selectScene(0);
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.toString();
        _loading = false;
      });
    }
  }

  void _selectScene(int index) {
    final project = _project;
    if (project == null || project.scenes.isEmpty) return;
    if (index < 0 || index >= project.scenes.length) return;
    final scene = project.scenes[index] as Map<String, dynamic>;
    _selectedScene = index;
    _dialogueController.text = (scene['dialogue'] as String?) ?? '';
    _durationController.text = (scene['durationMs'] ?? 5000).toString();
    _backgroundController.text = (scene['backgroundPrompt'] as String?) ?? '';
    setState(() {});
  }

  void _scheduleAutosave() {
    _autosaveTimer?.cancel();
    _autosaveTimer = Timer(const Duration(seconds: 2), _saveProject);
  }

  Future<void> _saveProject() async {
    final project = _project;
    if (project == null) return;
    project.title = _titleController.text.trim().isEmpty ? project.title : _titleController.text.trim();
    project.data['story'] = _storyController.text;
    if (project.scenes.isNotEmpty) {
      final scene = project.scenes[_selectedScene] as Map<String, dynamic>;
      scene['dialogue'] = _dialogueController.text;
      final duration = int.tryParse(_durationController.text);
      if (duration != null && duration > 0) scene['durationMs'] = duration;
      scene['backgroundPrompt'] = _backgroundController.text;
      scene['background'] = _backgroundController.text;
      final textTracks = scene['textTracks'];
      if (textTracks is List && textTracks.isNotEmpty && textTracks.first is Map) {
        (textTracks.first as Map<String, dynamic>)['text'] = _dialogueController.text;
        (textTracks.first as Map<String, dynamic>)['endMs'] = scene['durationMs'];
      }
    }
    try {
      await _store.saveProject(project);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Project saved')));
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Save failed: $error')));
    }
  }

  Future<void> _render({Set<String>? regenerate}) async {
    final project = _project;
    if (project == null) return;
    setState(() {
      _rendering = true;
      _renderError = null;
    });
    try {
      await _saveProject();
      final manifest = Map<String, dynamic>.from(project.toJson());
      if (regenerate != null && regenerate.isNotEmpty) {
        manifest['regenerateSceneIds'] = regenerate.toList();
      }
      final uri = Uri.parse(_backendUrlController.text.trim());
      final response = await http.post(uri, headers: <String, String>{'Content-Type': 'application/json'}, body: jsonEncode(manifest)).timeout(const Duration(minutes: 15));
      if (response.statusCode != 200) {
        throw Exception('Render failed: HTTP ${response.statusCode} ${response.body}');
      }
      final dir = await getApplicationDocumentsDirectory();
      final file = File('${dir.path}/studio_${widget.projectId}.mp4');
      await file.writeAsBytes(response.bodyBytes, flush: true);
      project.data['renderedVideoPath'] = file.path;
      await _store.saveProject(project);
      _videoController?.dispose();
      final controller = VideoPlayerController.file(file);
      await controller.initialize();
      await controller.setLooping(true);
      if (!mounted) return;
      setState(() {
        _videoFile = file;
        _videoController = controller;
        _rendering = false;
      });
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Rendered video: ${file.path}')));
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _renderError = error.toString();
        _rendering = false;
      });
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Render failed: $error')));
    }
  }

  Future<void> _regenerateSelectedScene() async {
    final project = _project;
    if (project == null || project.scenes.isEmpty) return;
    final scene = project.scenes[_selectedScene] as Map<String, dynamic>;
    final id = scene['id'] as String;
    await _render(regenerate: <String>{id});
  }

  Future<void> _exportVideo() async {
    final file = _videoFile;
    if (file == null) return;
    final path = await FilePicker.saveFile(dialogTitle: 'Export MP4', fileName: 'shanara-studio.mp4', bytes: await file.readAsBytes());
    if (path == null) return;
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Exported to $path')));
  }

  Future<void> _shareVideo() async {
    final file = _videoFile;
    if (file == null) return;
    try {
      await ShareService.shareFile(file.path);
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Share sheet opened')));
    } catch (error) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text('Share failed: $error')));
    }
  }

  @override
  void dispose() {
    _autosaveTimer?.cancel();
    _titleController.dispose();
    _storyController.dispose();
    _dialogueController.dispose();
    _durationController.dispose();
    _backgroundController.dispose();
    _backendUrlController.dispose();
    _videoController?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (_loading) return const Scaffold(body: Center(child: CircularProgressIndicator()));
    if (_error != null) return Scaffold(appBar: AppBar(), body: Center(child: Text(_error!)));
    final project = _project!;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Video Studio'),
        actions: [
          IconButton(icon: const Icon(Icons.save), onPressed: _saveProject),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(12),
        children: [
          TextField(controller: _titleController, decoration: const InputDecoration(labelText: 'Project title'), onChanged: (_) => _scheduleAutosave()),
          const SizedBox(height: 8),
          TextField(controller: _storyController, minLines: 3, maxLines: 6, decoration: const InputDecoration(labelText: 'Story', border: OutlineInputBorder()), onChanged: (_) => _scheduleAutosave()),
          const SizedBox(height: 8),
          TextField(controller: _backendUrlController, decoration: const InputDecoration(labelText: 'Render backend URL', border: OutlineInputBorder())),
          const SizedBox(height: 12),
          if (_videoController != null && _videoController!.value.isInitialized) ...[
            AspectRatio(aspectRatio: _videoController!.value.aspectRatio, child: VideoPlayer(_videoController!)),
            Row(children: [
              IconButton(icon: Icon(_videoController!.value.isPlaying ? Icons.pause : Icons.play_arrow), onPressed: () {
                setState(() {
                  if (_videoController!.value.isPlaying) {
                    _videoController!.pause();
                  } else {
                    _videoController!.play();
                  }
                });
              }),
              Expanded(child: Text('${_videoController!.value.position.inSeconds}s / ${_videoController!.value.duration.inSeconds}s')),
            ]),
            Text('Resolution: ${_videoController!.value.size.width.toInt()}x${_videoController!.value.size.height.toInt()}'),
          ] else
            const Padding(padding: EdgeInsets.all(12), child: Text('No rendered video yet.')),
          const SizedBox(height: 12),
          Row(children: [
            FilledButton.icon(onPressed: _rendering ? null : () => _render(), icon: _rendering ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2)) : const Icon(Icons.movie), label: Text(_rendering ? 'Rendering...' : 'Render full video')),
            const SizedBox(width: 8),
            OutlinedButton.icon(onPressed: _rendering ? null : _regenerateSelectedScene, icon: const Icon(Icons.refresh), label: const Text('Regenerate scene')),
          ]),
          if (_renderError != null) ...[
            const SizedBox(height: 8),
            Text(_renderError!, style: TextStyle(color: Theme.of(context).colorScheme.error)),
          ],
          if (_videoFile != null) ...[
            const SizedBox(height: 8),
            Row(children: [
              OutlinedButton.icon(onPressed: _exportVideo, icon: const Icon(Icons.download), label: const Text('Export MP4')),
              const SizedBox(width: 8),
              OutlinedButton.icon(onPressed: _shareVideo, icon: const Icon(Icons.share), label: const Text('Share MP4')),
            ]),
          ],
          const SizedBox(height: 16),
          Text('Scene timeline', style: Theme.of(context).textTheme.titleMedium),
          SizedBox(
            height: 110,
            child: ListView.builder(
              scrollDirection: Axis.horizontal,
              itemCount: project.scenes.length,
              itemBuilder: (context, index) {
                final scene = project.scenes[index] as Map<String, dynamic>;
                return GestureDetector(
                  onTap: () => _selectScene(index),
                  child: Container(
                    width: 120,
                    margin: const EdgeInsets.all(6),
                    decoration: BoxDecoration(
                      border: Border.all(color: index == _selectedScene ? Theme.of(context).colorScheme.primary : Colors.grey, width: index == _selectedScene ? 3 : 1),
                      borderRadius: BorderRadius.circular(8),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(6),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text('Scene ${index + 1}', style: Theme.of(context).textTheme.labelMedium),
                          Text((scene['dialogue'] as String? ?? '').substring(0, ((scene['dialogue'] as String?) ?? '').length.clamp(0, 24)), style: Theme.of(context).textTheme.bodySmall, maxLines: 2, overflow: TextOverflow.ellipsis),
                          Text('${scene['durationMs']} ms', style: Theme.of(context).textTheme.bodySmall),
                          Text((scene['character'] as String?) ?? '', style: Theme.of(context).textTheme.bodySmall),
                        ],
                      ),
                    ),
                  ),
                );
              },
            ),
          ),
          const SizedBox(height: 16),
          Text('Selected scene editor', style: Theme.of(context).textTheme.titleMedium),
          if (project.scenes.isNotEmpty) ...[
            DropdownButtonFormField<String>(
              initialValue: (project.scenes[_selectedScene] as Map<String, dynamic>)['characterId'] as String?,
              decoration: const InputDecoration(labelText: 'Character'),
              items: _characters.map((c) => DropdownMenuItem<String>(value: c.id, child: Text(c.name))).toList(),
              onChanged: (value) {
                if (value == null) return;
                final scene = project.scenes[_selectedScene] as Map<String, dynamic>;
                final char = _characters.firstWhere((c) => c.id == value, orElse: () => Character(id: value, name: value));
                scene['characterId'] = value;
                scene['characterProfile'] = Map<String, dynamic>.from(char.toJson());
                scene['character'] = char.name;
                _scheduleAutosave();
                setState(() {});
              },
            ),
            const SizedBox(height: 8),
            TextField(controller: _dialogueController, minLines: 2, maxLines: 4, decoration: const InputDecoration(labelText: 'Dialogue / narration', border: OutlineInputBorder()), onChanged: (_) => _scheduleAutosave()),
            const SizedBox(height: 8),
            TextField(controller: _durationController, keyboardType: TextInputType.number, decoration: const InputDecoration(labelText: 'Duration (ms)'), onChanged: (_) => _scheduleAutosave()),
            const SizedBox(height: 8),
            TextField(controller: _backgroundController, decoration: const InputDecoration(labelText: 'Background prompt'), onChanged: (_) => _scheduleAutosave()),
          ],
        ],
      ),
    );
  }
}