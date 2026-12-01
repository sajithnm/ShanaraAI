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
  Map<String, String> _thumbnailFiles = <String, String>{};
  http.Client? _renderClient;
  bool _cancelRequested = false;
  final TextEditingController _backendUrlController =
      TextEditingController(text: 'http://127.0.0.1:8000/render');

  final TextEditingController _titleController = TextEditingController();
  final TextEditingController _storyController = TextEditingController();
  final TextEditingController _dialogueController = TextEditingController();
  final TextEditingController _durationController = TextEditingController();
  final TextEditingController _backgroundController = TextEditingController();
  String _voiceProfile = 'character';
  double _musicVolume = 1.0;
  bool _subtitlesEnabled = true;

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
      _loadThumbnails();
    } catch (error) {
      if (!mounted) return;
      setState(() {
        _error = error.toString();
        _loading = false;
      });
    }
  }

  String get _backendBase => _backendUrlController.text.trim().replaceAll(RegExp(r'/render/?$'), '');

  Future<void> _loadThumbnails() async {
    final project = _project;
    if (project == null) return;
    try {
      final response = await http.get(Uri.parse('$_backendBase/thumbnails/${widget.projectId}/thumbnails.json'));
      if (response.statusCode != 200) return;
      final data = jsonDecode(response.body) as List<dynamic>;
      final map = <String, String>{};
      for (final item in data) {
        if (item is Map<String, dynamic>) {
          final sceneId = item['sceneId']?.toString();
          final file = item['file']?.toString();
          if (sceneId != null && file != null && file.isNotEmpty) {
            map[sceneId] = file;
          }
        }
      }
      if (!mounted) return;
      setState(() => _thumbnailFiles = map);
    } catch (_) {
      // Thumbnails are optional; ignore fetch failures.
    }
  }

  void _moveScene(int from, int to) {
    final project = _project;
    if (project == null) return;
    if (from < 0 || to < 0 || from >= project.scenes.length || to >= project.scenes.length) return;
    final scene = project.scenes.removeAt(from);
    project.scenes.insert(to, scene);
    _selectedScene = to;
    _selectScene(to);
    _scheduleAutosave();
    setState(() {});
  }

  void _duplicateScene(int index) {
    final project = _project;
    if (project == null || index < 0 || index >= project.scenes.length) return;
    final original = Map<String, dynamic>.from(project.scenes[index] as Map<String, dynamic>);
    original['id'] = 'scene-${project.scenes.length + 1}';
    original['name'] = 'Scene ${project.scenes.length + 1}';
    project.scenes.insert(index + 1, original);
    _selectedScene = index + 1;
    _selectScene(_selectedScene);
    _scheduleAutosave();
    setState(() {});
  }

  void _deleteScene(int index) {
    final project = _project;
    if (project == null || project.scenes.length <= 1) return;
    project.scenes.removeAt(index);
    if (_selectedScene >= project.scenes.length) _selectedScene = project.scenes.length - 1;
    _selectScene(_selectedScene);
    _scheduleAutosave();
    setState(() {});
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
    final vp = scene['voiceProfile'];
    _voiceProfile = vp is Map ? (vp['voice']?.toString() ?? 'character') : 'character';
    _musicVolume = (scene['musicVolume'] as num?)?.toDouble() ?? 1.0;
    _subtitlesEnabled = scene['subtitlesEnabled'] as bool? ?? true;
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
      scene['voiceProfile'] = <String, dynamic>{'voice': _voiceProfile, 'speed': 175};
      scene['musicVolume'] = _musicVolume;
      scene['subtitlesEnabled'] = _subtitlesEnabled;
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
      _cancelRequested = false;
      _renderClient = http.Client();
      final uri = Uri.parse(_backendUrlController.text.trim());
      final request = http.Request('POST', uri)..headers['Content-Type'] = 'application/json'..body = jsonEncode(manifest);
      final streamed = await _renderClient!.send(request);
      if (_cancelRequested) throw Exception('Render cancelled');
      final response = await http.Response.fromStream(streamed).timeout(const Duration(minutes: 15));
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
    } finally {
      _renderClient?.close();
      _renderClient = null;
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
            if (_rendering) ...[
              const SizedBox(width: 8),
              OutlinedButton.icon(onPressed: () {
                _cancelRequested = true;
                _renderClient?.close();
              }, icon: const Icon(Icons.cancel), label: const Text('Cancel')),
            ],
          ]),
          const SizedBox(height: 8),
          Wrap(spacing: 8, children: [
            OutlinedButton.icon(onPressed: _selectedScene > 0 ? () => _moveScene(_selectedScene, _selectedScene - 1) : null, icon: const Icon(Icons.arrow_upward), label: const Text('Move up')),
            OutlinedButton.icon(onPressed: (_project != null && _selectedScene < _project!.scenes.length - 1) ? () => _moveScene(_selectedScene, _selectedScene + 1) : null, icon: const Icon(Icons.arrow_downward), label: const Text('Move down')),
            OutlinedButton.icon(onPressed: () => _duplicateScene(_selectedScene), icon: const Icon(Icons.copy), label: const Text('Duplicate')),
            OutlinedButton.icon(onPressed: (_project != null && _project!.scenes.length > 1) ? () => _deleteScene(_selectedScene) : null, icon: const Icon(Icons.delete_outline), label: const Text('Delete')),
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
                          if (_thumbnailFiles[scene['id']?.toString()] != null)
                            SizedBox(
                              height: 40,
                              child: Image.network(
                                '$_backendBase/thumbnails/${widget.projectId}/${_thumbnailFiles[scene['id']?.toString()]}',
                                fit: BoxFit.cover,
                                errorBuilder: (context, error, stackTrace) => const Icon(Icons.image_not_supported),
                              ),
                            )
                          else
                            const SizedBox(height: 40, child: Icon(Icons.movie_creation_outlined)),
                          Text('Scene ${index + 1}', style: Theme.of(context).textTheme.labelMedium),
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
            const SizedBox(height: 8),
            DropdownButtonFormField<String>(
              initialValue: _voiceProfile,
              decoration: const InputDecoration(labelText: 'Voice profile'),
              items: const <String>['character', 'narrator', 'child', 'lady']
                  .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                  .toList(),
              onChanged: (v) {
                if (v == null) return;
                setState(() => _voiceProfile = v);
                _scheduleAutosave();
              },
            ),
            const SizedBox(height: 8),
            Text('Music volume: ${_musicVolume.toStringAsFixed(2)}'),
            Slider(value: _musicVolume, min: 0.0, max: 1.0, onChanged: (v) {
              setState(() => _musicVolume = v);
              _scheduleAutosave();
            }),
            CheckboxListTile(
              value: _subtitlesEnabled,
              title: const Text('Subtitles enabled'),
              onChanged: (v) {
                setState(() => _subtitlesEnabled = v ?? true);
                _scheduleAutosave();
              },
            ),
          ],
        ],
      ),
    );
  }
}