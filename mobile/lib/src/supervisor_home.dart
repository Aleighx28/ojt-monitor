import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import 'api.dart';
import 'intern_home.dart';
import 'theme.dart';

class SupervisorShell extends StatefulWidget {
  const SupervisorShell({
    super.key,
    required this.api,
    required this.account,
    required this.onLogout,
  });

  final Api api;
  final UserAccount account;
  final Future<void> Function() onLogout;

  @override
  State<SupervisorShell> createState() => _SupervisorShellState();
}

class _SupervisorShellState extends State<SupervisorShell> {
  bool _loading = true;
  String? _error;
  int _filter = 0;
  List<PlacementSummary> _placements = [];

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

  int get _waitingCount => _placements.fold(
    0,
    (sum, item) => sum + item.pendingAttendance + item.pendingAccomplishments,
  );

  List<PlacementSummary> get _filtered {
    if (_filter == 1) {
      return _placements
          .where(
            (item) => item.pendingAttendance + item.pendingAccomplishments > 0,
          )
          .toList();
    }
    if (_filter == 2) {
      return _placements.where((item) => item.isActive).toList();
    }
    return _placements;
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: OjtColors.mist,
      body: SafeArea(
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(20, 12, 12, 4),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      'Supervisor overview',
                      style: Theme.of(context).textTheme.headlineSmall
                          ?.copyWith(fontWeight: FontWeight.w700),
                    ),
                  ),
                  AccountButton(
                    name: widget.account.fullName,
                    username: widget.account.username,
                    role: 'Company supervisor',
                    onLogout: widget.onLogout,
                  ),
                ],
              ),
            ),
            Expanded(child: _body()),
          ],
        ),
      ),
    );
  }

  Widget _body() {
    if (_loading) return const Center(child: CircularProgressIndicator());
    if (_error != null) {
      return EmptyState(
        icon: Icons.wifi_tethering_error_rounded,
        title: 'Could not load interns',
        body: _error!,
        action: 'Try again',
        onPressed: _load,
      );
    }
    return RefreshIndicator(
      color: OjtColors.primary,
      onRefresh: _load,
      child: ListView(
        physics: const AlwaysScrollableScrollPhysics(),
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
        children: [
          Text(
            widget.account.fullName,
            style: const TextStyle(color: OjtColors.muted),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: SoftCard(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        "Assigned interns",
                        style: TextStyle(color: OjtColors.muted),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        '${_placements.length}',
                        style: GoogleFonts.inter(
                          fontSize: 28,
                          fontWeight: FontWeight.w700,
                          fontFeatures: tabularNumbers,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: SoftCard(
                  onTap: () => setState(() => _filter = 1),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Waiting review',
                        style: TextStyle(color: OjtColors.muted),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        '$_waitingCount',
                        style: GoogleFonts.inter(
                          fontSize: 28,
                          fontWeight: FontWeight.w700,
                          color: OjtColors.warning,
                          fontFeatures: tabularNumbers,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          const Text(
            'Approve attendance and daily reports. Coordinates are supportive only.',
            style: TextStyle(color: OjtColors.muted, height: 1.4),
          ),
          const SizedBox(height: 16),
          FilterChipBar(
            labels: const ['All', 'On review', 'Active'],
            selected: _filter,
            onSelected: (value) => setState(() => _filter = value),
          ),
          const SizedBox(height: 14),
          if (_filtered.isEmpty)
            const SoftCard(
              child: Text(
                'No interns match this filter.',
                style: TextStyle(color: OjtColors.muted),
              ),
            ),
          for (final placement in _filtered) ...[
            SoftCard(
              onTap: () async {
                await Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) =>
                        ReviewScreen(api: widget.api, placement: placement),
                  ),
                );
                if (mounted) _load();
              },
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      CircleAvatar(
                        backgroundColor: OjtColors.softBlue,
                        child: Text(
                          initialsOf(placement.studentName),
                          style: const TextStyle(fontWeight: FontWeight.w700),
                        ),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              placement.studentName,
                              style: GoogleFonts.inter(
                                fontWeight: FontWeight.w700,
                                fontSize: 17,
                              ),
                            ),
                            Text(
                              placement.organization,
                              style: const TextStyle(color: OjtColors.muted),
                            ),
                          ],
                        ),
                      ),
                      StatusChip(
                        status:
                            placement.pendingAttendance +
                                    placement.pendingAccomplishments >
                                0
                            ? 'pending'
                            : placement.status,
                      ),
                      const Icon(
                        Icons.chevron_right_rounded,
                        color: OjtColors.muted,
                      ),
                    ],
                  ),
                  const SizedBox(height: 14),
                  Text(
                    '${placement.validatedHours} / ${placement.requiredHours} h · ${placement.pendingAttendance + placement.pendingAccomplishments} waiting',
                    style: const TextStyle(
                      color: OjtColors.muted,
                      fontSize: 13,
                      fontFeatures: tabularNumbers,
                    ),
                  ),
                  const SizedBox(height: 10),
                  ClipRRect(
                    borderRadius: BorderRadius.circular(999),
                    child: LinearProgressIndicator(
                      value: (placement.completion / 100).clamp(0, 1),
                      minHeight: 8,
                      backgroundColor: OjtColors.line,
                      color: OjtColors.primary,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 10),
          ],
        ],
      ),
    );
  }
}

class ReviewScreen extends StatefulWidget {
  const ReviewScreen({super.key, required this.api, required this.placement});

  final Api api;
  final PlacementSummary placement;

  @override
  State<ReviewScreen> createState() => _ReviewScreenState();
}

class _ReviewScreenState extends State<ReviewScreen> {
  List<Map<String, dynamic>> _attendance = [];
  List<Map<String, dynamic>> _reports = [];
  bool _loading = true;
  int _tab = 0;

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    try {
      final attendance = await widget.api.attendance(
        placementId: widget.placement.id,
      );
      final reports = await widget.api.accomplishments(
        placementId: widget.placement.id,
      );
      if (mounted) {
        setState(() {
          _attendance = attendance;
          _reports = reports;
        });
      }
    } on ApiException catch (error) {
      if (mounted) showNotice(context, error.message);
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _decide({
    required bool attendance,
    required int id,
    required String status,
  }) async {
    final remarks = await _askRemarks(status);
    if (!mounted || remarks == null) return;
    try {
      if (attendance) {
        await widget.api.validateAttendance(id, status, remarks);
      } else {
        await widget.api.validateAccomplishment(id, status, remarks);
      }
      if (mounted) await _load();
    } on ApiException catch (error) {
      if (mounted) showNotice(context, error.message);
    }
  }

  Future<String?> _askRemarks(String status) {
    var remarks = '';
    return showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        scrollable: true,
        backgroundColor: OjtColors.paper,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(24)),
        title: Text(
          status == 'approved' ? 'Approve submission' : 'Reject submission',
        ),
        content: TextField(
          onChanged: (value) => remarks = value,
          decoration: const InputDecoration(labelText: 'Remarks'),
          maxLines: 3,
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, remarks.trim()),
            child: const Text('Confirm'),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final placement = widget.placement;
    final rows = _tab == 0 ? _attendance : _reports;
    return Scaffold(
      backgroundColor: OjtColors.mist,
      appBar: AppBar(
        title: Text(placement.studentName),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(context).push(
              MaterialPageRoute<void>(
                builder: (_) =>
                    EvaluationScreen(api: widget.api, placement: placement),
              ),
            ),
            child: const Text('Evaluate'),
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.fromLTRB(20, 8, 20, 28),
              children: [
                SoftCard(
                  child: Text(
                    '${placement.validatedHours} validated · ${placement.remainingHours} remaining of ${placement.requiredHours} h',
                    style: GoogleFonts.inter(
                      color: OjtColors.ink,
                      fontWeight: FontWeight.w600,
                      height: 1.4,
                      fontFeatures: tabularNumbers,
                    ),
                  ),
                ),
                const SizedBox(height: 14),
                FilterChipBar(
                  labels: [
                    'Attendance (${_attendance.length})',
                    'Reports (${_reports.length})',
                  ],
                  selected: _tab,
                  onSelected: (value) => setState(() => _tab = value),
                ),
                const SizedBox(height: 14),
                if (rows.isEmpty)
                  SoftCard(
                    child: Text(
                      _tab == 0 ? 'No attendance yet.' : 'No reports yet.',
                      style: const TextStyle(color: OjtColors.muted),
                    ),
                  ),
                for (final row in rows) ...[
                  SoftCard(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          children: [
                            Expanded(
                              child: Text(
                                _tab == 0
                                    ? '${row['date']} · ${row['hours']} h'
                                    : row['date'].toString(),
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
                          _tab == 0
                              ? '${row['time_in']} – ${row['time_out']}\n${row['remarks'] ?? ''}${_coords(row)}'
                              : '${row['activities']}\n\n${row['narrative']}',
                          style: const TextStyle(height: 1.4),
                        ),
                        if (row['supervisor_remarks'] case final String remarks
                            when remarks.trim().isNotEmpty) ...[
                          const SizedBox(height: 12),
                          Text(
                            'Supervisor remarks',
                            style: Theme.of(context).textTheme.labelLarge,
                          ),
                          Text(remarks, style: const TextStyle(height: 1.4)),
                        ],
                        if (row['status'] == 'pending') ...[
                          const SizedBox(height: 14),
                          Row(
                            children: [
                              Expanded(
                                child: FilledButton(
                                  onPressed: () => _decide(
                                    attendance: _tab == 0,
                                    id: row['id'] as int,
                                    status: 'approved',
                                  ),
                                  child: const Text('Approve'),
                                ),
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                child: OutlinedButton(
                                  onPressed: () => _decide(
                                    attendance: _tab == 0,
                                    id: row['id'] as int,
                                    status: 'rejected',
                                  ),
                                  child: const Text('Reject'),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ],
                    ),
                  ),
                  const SizedBox(height: 10),
                ],
              ],
            ),
    );
  }

  String _coords(Map<String, dynamic> row) {
    if (row['latitude'] == null || row['longitude'] == null) {
      return '\nNo coordinates captured.';
    }
    return '\nSupportive coordinates: ${row['latitude']}, ${row['longitude']}';
  }
}

class EvaluationScreen extends StatefulWidget {
  const EvaluationScreen({
    super.key,
    required this.api,
    required this.placement,
  });

  final Api api;
  final PlacementSummary placement;

  @override
  State<EvaluationScreen> createState() => _EvaluationScreenState();
}

class _EvaluationScreenState extends State<EvaluationScreen> {
  int _technical = 3;
  int _attitude = 3;
  int _punctuality = 3;
  int _communication = 3;
  int _initiative = 3;
  String _assessment = 'satisfactory';
  bool _isFinal = false;
  final TextEditingController _comments = TextEditingController();
  bool _saving = false;
  List<Map<String, dynamic>> _existing = [];

  static const _assessments = {
    'excellent': 'Excellent',
    'very_satisfactory': 'Very satisfactory',
    'satisfactory': 'Satisfactory',
    'needs_improvement': 'Needs improvement',
    'unsatisfactory': 'Unsatisfactory',
  };

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _comments.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final rows = await widget.api.evaluations(
        placementId: widget.placement.id,
      );
      if (mounted) setState(() => _existing = rows);
    } on ApiException catch (error) {
      if (mounted) showNotice(context, error.message);
    }
  }

  Future<void> _submit() async {
    setState(() => _saving = true);
    try {
      await widget.api.submitEvaluation({
        'placement': widget.placement.id,
        'technical_skill': _technical,
        'work_attitude': _attitude,
        'punctuality': _punctuality,
        'communication': _communication,
        'initiative': _initiative,
        'comments': _comments.text.trim(),
        'final_assessment': _assessment,
        'is_final': _isFinal,
      });
      _comments.clear();
      await _load();
      if (mounted) showNotice(context, 'Evaluation saved.');
    } on ApiException catch (error) {
      if (mounted) showNotice(context, error.message);
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: OjtColors.mist,
      appBar: AppBar(title: Text('Evaluate ${widget.placement.studentName}')),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(20, 12, 20, 28),
        children: [
          SoftCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Text(
                  'Rate each area from 1 to 5. The overall rating is averaged by the server.',
                  style: TextStyle(color: OjtColors.muted),
                ),
                const SizedBox(height: 16),
                _ScoreRow(
                  label: 'Technical skill',
                  value: _technical,
                  onChanged: (value) => setState(() => _technical = value),
                ),
                _ScoreRow(
                  label: 'Work attitude',
                  value: _attitude,
                  onChanged: (value) => setState(() => _attitude = value),
                ),
                _ScoreRow(
                  label: 'Punctuality',
                  value: _punctuality,
                  onChanged: (value) => setState(() => _punctuality = value),
                ),
                _ScoreRow(
                  label: 'Communication',
                  value: _communication,
                  onChanged: (value) => setState(() => _communication = value),
                ),
                _ScoreRow(
                  label: 'Initiative',
                  value: _initiative,
                  onChanged: (value) => setState(() => _initiative = value),
                ),
                DropdownButtonFormField<String>(
                  initialValue: _assessment,
                  decoration: const InputDecoration(
                    labelText: 'Final assessment',
                  ),
                  items: [
                    for (final entry in _assessments.entries)
                      DropdownMenuItem(
                        value: entry.key,
                        child: Text(entry.value),
                      ),
                  ],
                  onChanged: (value) {
                    if (value != null) setState(() => _assessment = value);
                  },
                ),
                SwitchListTile(
                  contentPadding: EdgeInsets.zero,
                  title: const Text('This is the final evaluation'),
                  value: _isFinal,
                  activeThumbColor: OjtColors.primary,
                  onChanged: (value) => setState(() => _isFinal = value),
                ),
                TextField(
                  controller: _comments,
                  decoration: const InputDecoration(labelText: 'Comments'),
                  maxLines: 4,
                ),
                const SizedBox(height: 12),
                FilledButton(
                  onPressed: _saving ? null : _submit,
                  child: Text(_saving ? 'Saving…' : 'Save evaluation'),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          for (final row in _existing) ...[
            SoftCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Expanded(
                        child: Text(
                          '${row['overall_rating']} / 5 · ${row['final_assessment']}',
                          style: GoogleFonts.inter(
                            fontWeight: FontWeight.w700,
                            fontFeatures: tabularNumbers,
                          ),
                        ),
                      ),
                      if (row['is_final'] == true)
                        const StatusChip(status: 'final'),
                    ],
                  ),
                  const SizedBox(height: 8),
                  Text(
                    row['comments'].toString(),
                    style: const TextStyle(color: OjtColors.muted),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 10),
          ],
        ],
      ),
    );
  }
}

class _ScoreRow extends StatelessWidget {
  const _ScoreRow({
    required this.label,
    required this.value,
    required this.onChanged,
  });

  final String label;
  final int value;
  final ValueChanged<int> onChanged;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: GoogleFonts.inter(fontWeight: FontWeight.w700)),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            children: [
              for (var score = 1; score <= 5; score++)
                ChoiceChip(
                  label: Text(
                    '$score',
                    style: const TextStyle(fontFeatures: tabularNumbers),
                  ),
                  selected: value == score,
                  selectedColor: OjtColors.primary,
                  labelStyle: TextStyle(
                    color: value == score ? Colors.white : OjtColors.ink,
                    fontWeight: FontWeight.w700,
                  ),
                  side: BorderSide(
                    color: value == score ? OjtColors.primary : OjtColors.line,
                  ),
                  onSelected: (_) => onChanged(score),
                ),
            ],
          ),
        ],
      ),
    );
  }
}
