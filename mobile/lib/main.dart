import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

import 'src/api.dart';
import 'src/intern_home.dart';
import 'src/login_screen.dart';
import 'src/supervisor_home.dart';
import 'src/theme.dart';

void main() {
  runApp(const OjtApp());
}

class OjtApp extends StatefulWidget {
  const OjtApp({super.key});

  @override
  State<OjtApp> createState() => _OjtAppState();
}

class _OjtAppState extends State<OjtApp> {
  final Session _session = Session();
  final _navigator = GlobalKey<NavigatorState>();
  late final Api _api = Api(_session, onExpired: _expired);
  UserAccount? _account;
  bool _loading = true;
  String? _restoreError;
  String? _loginNotice;

  @override
  void initState() {
    super.initState();
    _restore();
  }

  Future<void> _restore() async {
    setState(() {
      _loading = true;
      _restoreError = null;
    });
    try {
      await _session.load();
      if (_session.refresh != null) {
        _account = await _api.me();
      }
    } on ApiException catch (error) {
      if (error.statusCode != 401) _restoreError = error.message;
    } catch (_) {
      _loginNotice = 'Could not restore your session. Please sign in again.';
    }
    if (mounted) setState(() => _loading = false);
  }

  Future<UserAccount> _login(
    String baseUrl,
    String username,
    String password,
  ) async {
    await _session.saveBase(baseUrl);
    final account = await _api.login(username, password);
    if (mounted) setState(() => _account = account);
    return account;
  }

  Future<void> _logout() async {
    String? notice;
    try {
      await _api.revokeSession();
    } on ApiException {
      notice =
          'Signed out on this device. The server could not confirm sign-out.';
    }
    try {
      await _session.clearAuth();
    } catch (_) {
      notice = 'Could not remove the saved session from this device.';
    }
    _showLogin(notice);
  }

  void _expired() => _showLogin('Your session expired. Please sign in again.');

  void _showLogin([String? notice]) {
    if (!mounted) return;
    _navigator.currentState?.popUntil((route) => route.isFirst);
    setState(() {
      _account = null;
      _loginNotice = notice;
    });
  }

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'OJT Monitor',
      navigatorKey: _navigator,
      debugShowCheckedModeBanner: false,
      theme: buildOjtTheme(),
      home: AnimatedSwitcher(
        duration: const Duration(milliseconds: 280),
        child: _loading
            ? const Scaffold(
                key: ValueKey('boot'),
                backgroundColor: OjtColors.mist,
                body: Center(child: CircularProgressIndicator()),
              )
            : KeyedSubtree(
                key: ValueKey(_account?.username ?? 'login'),
                child: _home(),
              ),
      ),
    );
  }

  Widget _home() {
    if (_restoreError case final error?) {
      return Scaffold(
        body: SafeArea(
          child: Center(
            child: Padding(
              padding: const EdgeInsets.all(24),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(error, textAlign: TextAlign.center),
                  const SizedBox(height: 16),
                  FilledButton(onPressed: _restore, child: const Text('Retry')),
                  TextButton(
                    onPressed: () async {
                      try {
                        await _session.clearAuth();
                      } catch (_) {
                        // The in-memory session was cleared before storage was accessed.
                      }
                      if (mounted) {
                        setState(() {
                          _restoreError = null;
                          _loginNotice = 'Please sign in again.';
                        });
                      }
                    },
                    child: const Text('Sign in again'),
                  ),
                ],
              ),
            ),
          ),
        ),
      );
    }
    final account = _account;
    if (account == null) {
      return LoginScreen(
        initialBaseUrl: _session.baseUrl,
        onSubmit: _login,
        notice: _loginNotice,
      );
    }
    if (account.role == 'intern') {
      return InternShell(api: _api, account: account, onLogout: _logout);
    }
    if (account.role == 'supervisor') {
      return SupervisorShell(api: _api, account: account, onLogout: _logout);
    }
    return StaffNotice(
      account: account,
      baseUrl: _session.baseUrl,
      onLogout: _logout,
    );
  }
}

class StaffNotice extends StatelessWidget {
  const StaffNotice({
    super.key,
    required this.account,
    required this.baseUrl,
    required this.onLogout,
  });

  final UserAccount account;
  final String baseUrl;
  final Future<void> Function() onLogout;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: OjtColors.mist,
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Align(
                alignment: Alignment.centerRight,
                child: TextButton(
                  onPressed: onLogout,
                  child: const Text('Log out'),
                ),
              ),
              const Spacer(),
              SoftCard(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      account.fullName,
                      style: GoogleFonts.inter(
                        fontSize: 28,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    const SizedBox(height: 10),
                    Text(
                      'Coordinator and administrator monitoring lives in the Django dashboard at $baseUrl/dashboard/. Interns and company supervisors use this app.',
                      style: const TextStyle(
                        color: OjtColors.muted,
                        height: 1.45,
                      ),
                    ),
                  ],
                ),
              ),
              const Spacer(),
            ],
          ),
        ),
      ),
    );
  }
}
