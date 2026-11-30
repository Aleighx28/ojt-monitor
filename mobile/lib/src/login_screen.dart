import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import 'api.dart';
import 'theme.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({
    super.key,
    required this.initialBaseUrl,
    required this.onSubmit,
    this.notice,
  });

  final String initialBaseUrl;
  final String? notice;
  final Future<UserAccount> Function(
    String baseUrl,
    String username,
    String password,
  )
  onSubmit;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  late final TextEditingController _baseUrl = TextEditingController(
    text: widget.initialBaseUrl,
  );
  final TextEditingController _username = TextEditingController();
  final TextEditingController _password = TextEditingController();
  bool _busy = false;
  bool _obscure = true;
  late bool _showForm = widget.notice != null;
  late bool _showServer = !Session.isValidBaseUrl(widget.initialBaseUrl);
  late String? _error = widget.notice;

  @override
  void dispose() {
    _baseUrl.dispose();
    _username.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_busy) return;
    if (_username.text.trim().isEmpty || _password.text.isEmpty) {
      setState(() => _error = 'Enter your username and password.');
      return;
    }
    if (!Session.isValidBaseUrl(_baseUrl.text)) {
      setState(() {
        _showServer = true;
        _error =
            'Enter a valid server address, such as https://ojt.example.com.';
      });
      return;
    }
    setState(() {
      _busy = true;
      _error = null;
    });
    try {
      await widget.onSubmit(
        _baseUrl.text,
        _username.text.trim(),
        _password.text,
      );
    } on ApiException catch (error) {
      if (mounted) setState(() => _error = error.message);
    } catch (_) {
      if (mounted) {
        setState(
          () => _error =
              'Sign-in failed. Check the server address and try again.',
        );
      }
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: OjtColors.mist,
      body: SafeArea(
        child: AnimatedSwitcher(
          duration: MediaQuery.disableAnimationsOf(context)
              ? Duration.zero
              : const Duration(milliseconds: 220),
          child: _showForm ? _buildForm() : _buildWelcome(),
        ),
      ),
    );
  }

  Widget _buildWelcome() {
    const verticalPadding = 48.0;
    final text = Theme.of(context).textTheme;
    return LayoutBuilder(
      key: const ValueKey('welcome'),
      builder: (context, constraints) => SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(24, 20, 24, 28),
        child: Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(
              maxWidth: 440,
              minHeight: (constraints.maxHeight - verticalPadding).clamp(
                0.0,
                double.infinity,
              ),
            ),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Row(
                  children: [
                    DecoratedBox(
                      decoration: BoxDecoration(
                        color: OjtColors.primary,
                        borderRadius: BorderRadius.circular(12),
                      ),
                      child: const Padding(
                        padding: EdgeInsets.all(10),
                        child: Icon(
                          Icons.school_outlined,
                          color: Colors.white,
                          size: 22,
                        ),
                      ),
                    ),
                    const SizedBox(width: 12),
                    Flexible(
                      child: Text(
                        'OJT Monitor',
                        style: text.titleMedium?.copyWith(
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ),
                  ],
                ),
                Padding(
                  padding: const EdgeInsets.symmetric(vertical: 26),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const _WelcomeArtwork(),
                      const SizedBox(height: 24),
                      Semantics(
                        header: true,
                        child: Text(
                          'Internship,\none day at a time.',
                          style: text.headlineLarge?.copyWith(
                            color: OjtColors.ink,
                            fontWeight: FontWeight.w800,
                            letterSpacing: -1.1,
                            height: 1.09,
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                      Text(
                        'Log attendance, submit daily reports, and track your OJT hours.',
                        style: text.bodyMedium?.copyWith(
                          color: OjtColors.muted,
                          height: 1.5,
                        ),
                      ),
                    ],
                  ),
                ),
                FilledButton.icon(
                  onPressed: () => setState(() => _showForm = true),
                  icon: const Icon(Icons.arrow_forward_rounded),
                  iconAlignment: IconAlignment.end,
                  label: const Text('Sign in'),
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildForm() {
    return Container(
      key: const ValueKey('form'),
      color: OjtColors.mist,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(24, 18, 24, 28),
        children: [
          Row(
            children: [
              IconButton(
                tooltip: 'Back',
                onPressed: () => setState(() => _showForm = false),
                icon: const Icon(Icons.arrow_back_rounded),
              ),
              const Spacer(),
              TextButton(
                onPressed: () => setState(() => _showServer = !_showServer),
                child: const Text('Server'),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            'Sign in',
            style: GoogleFonts.inter(fontSize: 34, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 8),
          const Text(
            'Interns and company supervisors use this app.',
            style: TextStyle(color: OjtColors.muted),
          ),
          const SizedBox(height: 22),
          SoftCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                TextField(
                  controller: _username,
                  decoration: const InputDecoration(
                    labelText: 'Username',
                    prefixIcon: Icon(Icons.person_outline_rounded),
                  ),
                  textInputAction: TextInputAction.next,
                ),
                const SizedBox(height: 12),
                TextField(
                  controller: _password,
                  decoration: InputDecoration(
                    labelText: 'Password',
                    prefixIcon: const Icon(Icons.lock_outline_rounded),
                    suffixIcon: IconButton(
                      onPressed: () => setState(() => _obscure = !_obscure),
                      icon: Icon(
                        _obscure
                            ? Icons.visibility_outlined
                            : Icons.visibility_off_outlined,
                      ),
                    ),
                  ),
                  obscureText: _obscure,
                  onSubmitted: (_) => _busy ? null : _submit(),
                ),
                if (_showServer) ...[
                  const SizedBox(height: 12),
                  TextField(
                    controller: _baseUrl,
                    decoration: const InputDecoration(
                      labelText: 'Server address',
                      hintText: 'https://ojt.example.com',
                      prefixIcon: Icon(Icons.dns_outlined),
                    ),
                    keyboardType: TextInputType.url,
                  ),
                ],
                if (_error != null) ...[
                  const SizedBox(height: 12),
                  Semantics(
                    liveRegion: true,
                    child: Text(
                      _error!,
                      style: const TextStyle(color: OjtColors.danger),
                    ),
                  ),
                ],
                const SizedBox(height: 16),
                FilledButton(
                  onPressed: _busy ? null : _submit,
                  child: _busy
                      ? const SizedBox(
                          width: 22,
                          height: 22,
                          child: CircularProgressIndicator(
                            strokeWidth: 2.4,
                            color: OjtColors.ink,
                          ),
                        )
                      : const Text('Continue'),
                ),
              ],
            ),
          ),
          if (kDebugMode) const SizedBox(height: 16),
          if (kDebugMode)
            SoftCard(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Demo accounts',
                    style: GoogleFonts.inter(fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 8),
                  const Text('Intern · intern.ana / Intern@12345'),
                  const Text('Supervisor · supervisor.maria / Super@12345'),
                ],
              ),
            ),
        ],
      ),
    );
  }
}

class _WelcomeArtwork extends StatelessWidget {
  const _WelcomeArtwork();

  @override
  Widget build(BuildContext context) {
    return ExcludeSemantics(
      child: AspectRatio(
        aspectRatio: 1.65,
        child: ClipRRect(
          borderRadius: BorderRadius.circular(24),
          child: DecoratedBox(
            decoration: const BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.bottomLeft,
                end: Alignment.topRight,
                colors: [Color(0xFF181936), Color(0xFF3D3B90)],
              ),
            ),
            child: CustomPaint(
              painter: const _WorkflowOrbit(),
              child: Center(
                child: FractionallySizedBox(
                  widthFactor: 0.74,
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceBetween,
                    children: const [
                      _ArtworkTile(icon: Icons.schedule_rounded, angle: -0.12),
                      _ArtworkTile(
                        icon: Icons.description_outlined,
                        emphasized: true,
                      ),
                      _ArtworkTile(icon: Icons.task_alt_rounded, angle: 0.12),
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}

class _ArtworkTile extends StatelessWidget {
  const _ArtworkTile({
    required this.icon,
    this.angle = 0,
    this.emphasized = false,
  });

  final IconData icon;
  final double angle;
  final bool emphasized;

  @override
  Widget build(BuildContext context) {
    return Transform.rotate(
      angle: angle,
      child: Container(
        width: emphasized ? 62 : 46,
        height: emphasized ? 70 : 52,
        decoration: BoxDecoration(
          color: emphasized ? const Color(0xFFF0EFFF) : const Color(0xFF302E61),
          border: Border.all(color: const Color(0xFF8782C3)),
          borderRadius: BorderRadius.circular(14),
          boxShadow: const [
            BoxShadow(
              color: Color(0x33090926),
              blurRadius: 14,
              offset: Offset(0, 8),
            ),
          ],
        ),
        child: Icon(
          icon,
          size: emphasized ? 31 : 23,
          color: emphasized ? OjtColors.primary : const Color(0xFFE9E6FF),
        ),
      ),
    );
  }
}

class _WorkflowOrbit extends CustomPainter {
  const _WorkflowOrbit();

  @override
  void paint(Canvas canvas, Size size) {
    final center = size.center(Offset.zero);
    final orbit = Paint()
      ..color = const Color(0x358C86E5)
      ..style = PaintingStyle.stroke;
    for (final scale in [0.53, 0.78, 1.04, 1.31]) {
      canvas.drawOval(
        Rect.fromCenter(
          center: center,
          width: size.width * scale,
          height: size.height * scale,
        ),
        orbit,
      );
    }
    final line = Paint()
      ..color = const Color(0xFF817AC7)
      ..strokeWidth = 1.5;
    canvas.drawLine(
      Offset(size.width * 0.16, center.dy),
      Offset(size.width * 0.84, center.dy),
      line,
    );
  }

  @override
  bool shouldRepaint(_WorkflowOrbit oldDelegate) => false;
}
