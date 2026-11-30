import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:geolocator/geolocator.dart';
import 'package:google_fonts/google_fonts.dart';

import 'api.dart';
import 'theme.dart';

class InternShell extends StatefulWidget {
  const InternShell({
    super.key,
    required this.api,
    required this.account,
    required this.onLogout,
  });

  final Api api;
  final UserAccount account;
  final Future<void> Function() onLogout;

  @override
  State<InternShell> createState() => _InternShellState();
}

class _InternShellState extends State<InternShell> {
  int _index = 0;
  bool _pendingOnly = false;

  void _openTab(int index, {bool pendingOnly = false}) {
    setState(() {
      _index = index;
      _pendingOnly = pendingOnly;
    });
    if (index == 0) _load();
  }

  bool _loading = true;
  String? _error;
  List<PlacementSummary> _placements = [];

  PlacementSummary? get _placement {
    for (final placement in _placements) {
      if (placement.isActive) return placement;
    }
    return _placements.isEmpty ? null : _placements.first;
  }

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
      final rows = await widget.api.placements();
      if (mounted) setState(() => _placements = rows);
    } on ApiException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final placement = _placement;
    final pages = [
      ProgressPane(
        placement: placement,
        loading: _loading,
        error: _error,
        onRefresh: _load,
        onLogAttendance: () => _openTab(1),
        onPendingAttendance: () => _openTab(1, pendingOnly: true),
        onPendingReports: () => _openTab(2, pendingOnly: true),
      ),
      AttendancePane(
        api: widget.api,
        placement: placement,
        initiallyPending: _pendingOnly,
      ),
      AccomplishmentPane(
        api: widget.api,
        placement: placement,
        initiallyPending: _pendingOnly,
      ),
    ];
    final title = _index == 0
        ? 'Hi, ${widget.account.fullName}'
        : ['Overview', 'Attendance', 'Reports'][_index];
    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 12, 12, 4),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      title,
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w700),
                    ),
                  ),
                  AccountButton(
                    name: widget.account.fullName,
                    username: widget.account.username,
                    role: 'Student intern',
                    onLogout: widget.onLogout,
                  ),
                ],
              ),
            ),
            Expanded(
              child: KeyedSubtree(
                key: ValueKey((_index, _pendingOnly)),
                child: pages[_index],
              ),
            ),
          ],
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: _openTab,
        height: 68,
        backgroundColor: OjtColors.paper,
        indicatorColor: OjtColors.softBlue,
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.home_outlined),
            selectedIcon: Icon(Icons.home_rounded, color: OjtColors.primary),
            label: 'Home',
          ),
          NavigationDestination(
            icon: Icon(Icons.schedule_outlined),
            selectedIcon: Icon(
              Icons.schedule_rounded,
              color: OjtColors.primary,
            ),
            label: 'Attendance',
          ),
          NavigationDestination(
            icon: Icon(Icons.description_outlined),
            selectedIcon: Icon(
              Icons.description_rounded,
              color: OjtColors.primary,
            ),
            label: 'Reports',
          ),
        ],
      ),
    );
  }
}

class ProgressPane extends StatelessWidget {
  const ProgressPane({
    super.key,
    required this.placement,
    required this.loading,
    required this.error,
    required this.onRefresh,
    required this.onLogAttendance,
    required this.onPendingAttendance,
    required this.onPendingReports,
  });

  final PlacementSummary? placement;
  final bool loading;
  final String? error;
  final Future<void> Function() onRefresh;
  final VoidCallback onLogAttendance;
  final VoidCallback onPendingAttendance;
  final VoidCallback onPendingReports;

  @override
  Widget build(BuildContext context) {
    if (loading) return const Center(child: CircularProgressIndicator());
    if (error case final message?) {
      return EmptyState(
        icon: Icons.wifi_off_rounded,
        title: 'Could not load placement',
        body: message,
        action: 'Try again',
        onPressed: onRefresh,
      );
    }
    final current = placement;
    if (current == null) {
      return const EmptyState(
        icon: Icons.work_outline_rounded,
        title: 'No placement yet',
        body:
            'Your coordinator still needs to assign an organization and supervisor.',
      );
    }
    final theme = Theme.of(context).textTheme;
    final percent = '${current.completion.toStringAsFixed(0)}%';
    return RefreshIndicator(
      onRefresh: onRefresh,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 24),
        children: [
          SoftCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'OJT progress',
                  style: theme.titleMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 12),
                Text(
                  '$percent complete',
                  style: theme.headlineMedium?.copyWith(
                    fontWeight: FontWeight.w700,
                    color: OjtColors.primary,
                    fontFeatures: tabularNumbers,
                  ),
                ),
                const SizedBox(height: 12),
                LinearProgressIndicator(
                  value: (current.completion / 100).clamp(0, 1),
                  semanticsLabel: 'OJT hours completed',
                  borderRadius: BorderRadius.circular(8),
                  minHeight: 8,
                  backgroundColor: OjtColors.line,
                ),
                const SizedBox(height: 16),
                Wrap(
                  spacing: 24,
                  runSpacing: 10,
                  children: [
                    _HourTotal(
                      label: 'Validated',
                      value:
                          '${current.validatedHours} / ${current.requiredHours} h',
                    ),
                    _HourTotal(
                      label: 'Remaining',
                      value: '${current.remainingHours} h',
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          FilledButton.icon(
            onPressed: current.isActive ? onLogAttendance : null,
            icon: const Icon(Icons.add),
            label: const Text('Log attendance'),
          ),
          const SizedBox(height: 24),
          Text(
            'Awaiting validation',
            style: theme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          _PendingLink(
            icon: Icons.schedule_outlined,
            label: 'Attendance waiting',
            count: current.pendingAttendance,
            onTap: onPendingAttendance,
          ),
          const SizedBox(height: 8),
          _PendingLink(
            icon: Icons.description_outlined,
            label: 'Reports waiting',
            count: current.pendingAccomplishments,
            onTap: onPendingReports,
          ),
          const SizedBox(height: 24),
          Text(
            'Placement',
            style: theme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          SoftCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Wrap(
                  spacing: 12,
                  runSpacing: 8,
                  crossAxisAlignment: WrapCrossAlignment.center,
                  children: [
                    Text(
                      current.organization,
                      style: theme.titleMedium?.copyWith(
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    StatusChip(status: current.status),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  'Supervisor · ${current.supervisor}',
                  style: const TextStyle(color: OjtColors.muted),
                ),
                Text(
                  '${current.course} · ${current.studentId}',
                  style: const TextStyle(color: OjtColors.muted),
                ),
                Text(
                  '${current.startDate} – ${current.endDate}',
                  style: const TextStyle(
                    color: OjtColors.muted,
                    fontFeatures: tabularNumbers,
                  ),
                ),
                if (!current.isActive) ...[
                  const SizedBox(height: 12),
                  const Text(
                    'Attendance and reports open once this placement is marked active.',
                    style: TextStyle(color: OjtColors.warning),
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _HourTotal extends StatelessWidget {
  const _HourTotal({required this.label, required this.value});

  final String label;
  final String value;

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.start,
    children: [
      Text(label, style: const TextStyle(color: OjtColors.muted)),
      Text(
        value,
        style: const TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.w700,
          fontFeatures: tabularNumbers,
        ),
      ),
    ],
  );
}

class _PendingLink extends StatelessWidget {
  const _PendingLink({
    required this.icon,
    required this.label,
    required this.count,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final int count;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => SoftCard(
    padding: const EdgeInsets.all(12),
    onTap: onTap,
    child: Row(
      children: [
        Icon(icon, color: OjtColors.muted),
        const SizedBox(width: 12),
        Expanded(
          child: Text(
            label,
            style: const TextStyle(fontWeight: FontWeight.w600),
          ),
        ),
        Text(
          '$count',
          style: TextStyle(
            color: count > 0 ? OjtColors.warning : OjtColors.muted,
            fontWeight: FontWeight.w700,
            fontFeatures: tabularNumbers,
          ),
        ),
        const SizedBox(width: 8),
        const Icon(Icons.chevron_right_rounded, color: OjtColors.muted),
      ],
    ),
  );
}

class AttendancePane extends StatefulWidget {
  const AttendancePane({
    super.key,
    required this.api,
    required this.placement,
    this.initiallyPending = false,
  });

  final Api api;
  final PlacementSummary? placement;
  final bool initiallyPending;

  @override
  State<AttendancePane> createState() => _AttendancePaneState();
}

class _AttendancePaneState extends State<AttendancePane> {
  DateTime _date = DateTime.now();
  TimeOfDay _timeIn = const TimeOfDay(hour: 8, minute: 0);
  TimeOfDay _timeOut = const TimeOfDay(hour: 17, minute: 0);
  final TextEditingController _remarks = TextEditingController();
  double? _latitude;
  double? _longitude;
  String _locationNote = 'Location is optional and does not prove attendance.';
  bool _saving = false;
  bool _loading = false;
  late int _filter = widget.initiallyPending ? 1 : 0;
  late bool _showForm = !widget.initiallyPending;
  List<Map<String, dynamic>> _rows = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void didUpdateWidget(AttendancePane oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.placement?.id != widget.placement?.id) _load();
  }

  @override
  void dispose() {
    _remarks.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final placement = widget.placement;
    if (placement == null) return;
    setState(() => _loading = true);
    try {
      final rows = await widget.api.attendance(placementId: placement.id);
      if (mounted) setState(() => _rows = rows);
    } on ApiException catch (error) {
      if (mounted) showNotice(context, error.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _captureLocation() async {
    try {
      var permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
      }
      if (!mounted) return;
      if (permission == LocationPermission.denied ||
          permission == LocationPermission.deniedForever) {
        setState(
          () => _locationNote =
              'Location permission was not granted. You can still submit.',
        );
        return;
      }
      final position = await Geolocator.getCurrentPosition();
      if (!mounted) return;
      setState(() {
        _latitude = position.latitude;
        _longitude = position.longitude;
        _locationNote = 'Coordinates captured. Supportive context only.';
      });
    } catch (_) {
      if (!mounted) return;
      setState(
        () =>
            _locationNote = 'Location could not be read. You can still submit.',
      );
    }
  }

  Future<void> _submit() async {
    final placement = widget.placement;
    if (placement == null || !placement.isActive) {
      showNotice(
        context,
        'An active placement is required before attendance can be filed.',
      );
      return;
    }
    if (_timeOut.compareTo(_timeIn) <= 0) {
      showNotice(
        context,
        'Time out must be later than time in on the same day.',
      );
      return;
    }
    setState(() => _saving = true);
    try {
      final payload = <String, dynamic>{
        'placement': placement.id,
        'date': formatDate(_date),
        'time_in': formatTime(_timeIn),
        'time_out': formatTime(_timeOut),
        'remarks': _remarks.text.trim(),
      };
      if (_latitude != null && _longitude != null) {
        payload['latitude'] = _latitude!.toStringAsFixed(6);
        payload['longitude'] = _longitude!.toStringAsFixed(6);
      }
      await widget.api.submitAttendance(payload);
      if (!mounted) return;
      _remarks.clear();
      _latitude = null;
      _longitude = null;
      _locationNote = 'Submitted. Waiting for supervisor validation.';
      await _load();
    } on ApiException catch (error) {
      if (mounted) showNotice(context, error.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  List<Map<String, dynamic>> get _filtered {
    if (_filter == 1) {
      return _rows.where((row) => row['status'] == 'pending').toList();
    }
    if (_filter == 2) {
      return _rows.where((row) => row['status'] == 'approved').toList();
    }
    return _rows;
  }

  @override
  Widget build(BuildContext context) {
    final placement = widget.placement;
    if (placement == null) {
      return const EmptyState(
        icon: Icons.schedule_outlined,
        title: 'No placement',
        body: 'Attendance opens after a placement is assigned.',
      );
    }
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
      children: [
        OutlinedButton.icon(
          onPressed: () => setState(() => _showForm = !_showForm),
          icon: Icon(_showForm ? Icons.expand_less : Icons.add),
          label: Text(_showForm ? 'Hide attendance form' : 'Log attendance'),
        ),
        const SizedBox(height: 12),
        if (_showForm)
          SoftCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  'Log attendance',
                  style: GoogleFonts.inter(
                    fontSize: 20,
                    fontWeight: FontWeight.w700,
                  ),
                ),
                const SizedBox(height: 14),
                PickerTile(
                  icon: Icons.calendar_today_outlined,
                  label: 'Date',
                  value: formatDate(_date),
                  onTap: () async {
                    final picked = await showDatePicker(
                      context: context,
                      firstDate: DateTime(2020),
                      lastDate: DateTime(2100),
                      initialDate: _date,
                    );
                    if (picked != null && mounted) {
                      setState(() => _date = picked);
                    }
                  },
                ),
                const SizedBox(height: 10),
                Column(
                  children: [
                    PickerTile(
                      icon: Icons.login_rounded,
                      label: 'Time in',
                      value: displayTime(_timeIn),
                      onTap: () async {
                        final picked = await showTimePicker(
                          context: context,
                          initialTime: _timeIn,
                        );
                        if (picked != null && mounted) {
                          setState(() => _timeIn = picked);
                        }
                      },
                    ),
                    const SizedBox(height: 10),
                    PickerTile(
                      icon: Icons.logout_rounded,
                      label: 'Time out',
                      value: displayTime(_timeOut),
                      onTap: () async {
                        final picked = await showTimePicker(
                          context: context,
                          initialTime: _timeOut,
                        );
                        if (picked != null && mounted) {
                          setState(() => _timeOut = picked);
                        }
                      },
                    ),
                  ],
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _remarks,
                  decoration: const InputDecoration(labelText: 'Remarks'),
                  maxLines: 2,
                ),
                const SizedBox(height: 12),
                SoftCard(
                  color: OjtColors.mist,
                  padding: const EdgeInsets.all(12),
                  child: Text(
                    _locationNote,
                    style: const TextStyle(color: OjtColors.muted),
                  ),
                ),
                const SizedBox(height: 10),
                OutlinedButton.icon(
                  onPressed: _captureLocation,
                  icon: const Icon(Icons.my_location),
                  label: const Text('Capture location'),
                ),
                const SizedBox(height: 10),
                FilledButton(
                  onPressed: _saving || !placement.isActive ? null : _submit,
                  child: Text(_saving ? 'Submitting…' : 'Submit attendance'),
                ),
              ],
            ),
          ),
        const SizedBox(height: 18),
        FilterChipBar(
          labels: const ['All', 'Pending', 'Approved'],
          selected: _filter,
          onSelected: (value) => setState(() => _filter = value),
        ),
        const SizedBox(height: 12),
        if (_loading)
          const LinearProgressIndicator(minHeight: 2, color: OjtColors.primary),
        if (!_loading && _filtered.isEmpty)
          const SoftCard(
            child: Text('No attendance records match this filter.'),
          ),
        for (final row in _filtered) ...[
          SoftCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        '${row['date']} · ${row['hours']} h',
                        style: GoogleFonts.inter(
                          fontWeight: FontWeight.w700,
                          fontSize: 16,
                          fontFeatures: tabularNumbers,
                        ),
                      ),
                    ),
                    StatusChip(status: row['status'].toString()),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  '${row['time_in']} – ${row['time_out']}',
                  style: const TextStyle(color: OjtColors.muted),
                ),
              ],
            ),
          ),
          const SizedBox(height: 10),
        ],
      ],
    );
  }
}

class AccomplishmentPane extends StatefulWidget {
  const AccomplishmentPane({
    super.key,
    required this.api,
    required this.placement,
    this.initiallyPending = false,
  });

  final Api api;
  final PlacementSummary? placement;
  final bool initiallyPending;

  @override
  State<AccomplishmentPane> createState() => _AccomplishmentPaneState();
}

class _AccomplishmentPaneState extends State<AccomplishmentPane> {
  DateTime _date = DateTime.now();
  final TextEditingController _activities = TextEditingController();
  final TextEditingController _narrative = TextEditingController();
  String? _filePath;
  String? _fileName;
  bool _saving = false;
  bool _loading = true;
  late bool _showForm = !widget.initiallyPending;
  late int _filter = widget.initiallyPending ? 1 : 0;
  List<Map<String, dynamic>> _rows = [];

  Iterable<Map<String, dynamic>> get _filtered =>
      _filter == 1 ? _rows.where((row) => row['status'] == 'pending') : _rows;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void didUpdateWidget(AccomplishmentPane oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.placement?.id != widget.placement?.id) _load();
  }

  @override
  void dispose() {
    _activities.dispose();
    _narrative.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final placement = widget.placement;
    if (placement == null) return;
    setState(() => _loading = true);
    try {
      final rows = await widget.api.accomplishments(placementId: placement.id);
      if (mounted) setState(() => _rows = rows);
    } on ApiException catch (error) {
      if (mounted) showNotice(context, error.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _pickFile() async {
    final file = await FilePicker.pickFile(
      type: FileType.custom,
      allowedExtensions: const ['pdf', 'png', 'jpg', 'jpeg', 'doc', 'docx'],
    );
    final path = file?.path;
    if (file == null || path == null) return;
    setState(() {
      _filePath = path;
      _fileName = file.name;
    });
  }

  Future<void> _submit() async {
    final placement = widget.placement;
    if (placement == null || !placement.isActive) {
      showNotice(
        context,
        'An active placement is required before a daily report can be filed.',
      );
      return;
    }
    final activities = _activities.text.trim();
    final narrative = _narrative.text.trim();
    if (activities.isEmpty || narrative.isEmpty) {
      showNotice(context, 'Enter your activities and narrative.');
      return;
    }
    setState(() => _saving = true);
    try {
      final created = await widget.api.submitAccomplishment({
        'placement': placement.id,
        'date': formatDate(_date),
        'activities': activities,
        'narrative': narrative,
      });
      final path = _filePath;
      if (path != null) {
        await widget.api.uploadAttachment(created['id'] as int, path);
      }
      if (!mounted) return;
      _activities.clear();
      _narrative.clear();
      _filePath = null;
      _fileName = null;
      await _load();
      if (mounted) {
        showNotice(context, 'Daily report submitted for validation.');
      }
    } on ApiException catch (error) {
      if (mounted) showNotice(context, error.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final placement = widget.placement;
    if (placement == null) {
      return const EmptyState(
        icon: Icons.edit_note_outlined,
        title: 'No placement',
        body: 'Daily reports open after a placement is assigned.',
      );
    }
    return ListView(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 20),
      children: [
        OutlinedButton.icon(
          onPressed: () => setState(() => _showForm = !_showForm),
          icon: Icon(_showForm ? Icons.expand_less : Icons.add),
          label: Text(
            _showForm ? 'Hide daily report form' : 'Write daily report',
          ),
        ),
        const SizedBox(height: 12),
        if (_showForm)
          SoftCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                PickerTile(
                  icon: Icons.calendar_today_outlined,
                  label: 'Date',
                  value: formatDate(_date),
                  onTap: () async {
                    final picked = await showDatePicker(
                      context: context,
                      firstDate: DateTime(2020),
                      lastDate: DateTime(2100),
                      initialDate: _date,
                    );
                    if (picked != null && mounted) {
                      setState(() => _date = picked);
                    }
                  },
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _activities,
                  decoration: const InputDecoration(labelText: 'Activities'),
                  maxLines: 3,
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _narrative,
                  decoration: const InputDecoration(labelText: 'Narrative'),
                  maxLines: 3,
                ),
                const SizedBox(height: 12),
                OutlinedButton.icon(
                  onPressed: _pickFile,
                  icon: const Icon(Icons.attach_file_rounded),
                  label: Text(_fileName ?? 'Attach PDF, image, or document'),
                ),
                const SizedBox(height: 10),
                FilledButton(
                  onPressed: _saving || !placement.isActive ? null : _submit,
                  child: Text(_saving ? 'Submitting…' : 'Submit daily report'),
                ),
              ],
            ),
          ),
        const SizedBox(height: 16),
        FilterChipBar(
          labels: const ['All', 'Pending'],
          selected: _filter,
          onSelected: (value) => setState(() => _filter = value),
        ),
        const SizedBox(height: 12),
        if (_loading) const LinearProgressIndicator(minHeight: 2),
        if (!_loading && _filtered.isEmpty)
          const SoftCard(child: Text('No daily reports match this filter.')),
        for (final row in _filtered) ...[
          SoftCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        row['date'].toString(),
                        style: GoogleFonts.inter(fontWeight: FontWeight.w700),
                      ),
                    ),
                    StatusChip(status: row['status'].toString()),
                  ],
                ),
                const SizedBox(height: 8),
                Text(
                  row['activities'].toString(),
                  style: const TextStyle(height: 1.4),
                ),
              ],
            ),
          ),
          const SizedBox(height: 10),
        ],
      ],
    );
  }
}

String formatDate(DateTime value) {
  final month = value.month.toString().padLeft(2, '0');
  final day = value.day.toString().padLeft(2, '0');
  return '${value.year}-$month-$day';
}

String formatTime(TimeOfDay value) {
  final hour = value.hour.toString().padLeft(2, '0');
  final minute = value.minute.toString().padLeft(2, '0');
  return '$hour:$minute:00';
}

String displayTime(TimeOfDay value) {
  final hour = value.hourOfPeriod == 0 ? 12 : value.hourOfPeriod;
  final minute = value.minute.toString().padLeft(2, '0');
  final suffix = value.period == DayPeriod.am ? 'AM' : 'PM';
  return '$hour:$minute $suffix';
}

void showNotice(BuildContext context, String message) {
  ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
}
