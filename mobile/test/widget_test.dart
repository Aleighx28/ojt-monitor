import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ojt_monitor/main.dart';
import 'package:ojt_monitor/src/api.dart';
import 'package:ojt_monitor/src/intern_home.dart';
import 'package:ojt_monitor/src/login_screen.dart';
import 'package:ojt_monitor/src/supervisor_home.dart';
import 'package:ojt_monitor/src/theme.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  for (final attendance in [true, false]) {
    testWidgets(
      'supervisor can cancel and save ${attendance ? 'attendance' : 'report'} remarks',
      (tester) async {
        final api = _ReviewApi();
        await tester.pumpWidget(
          MaterialApp(
            home: ReviewScreen(
              api: api,
              placement: PlacementSummary.fromJson({
                'id': 1,
                'intern_name': 'Ana Reyes',
              }),
            ),
          ),
        );
        await tester.pumpAndSettle();
        if (!attendance) {
          await tester.tap(find.text('Reports (1)'));
          await tester.pumpAndSettle();
        }
        final action = attendance ? 'Approve' : 'Reject';
        await tester.tap(find.text(action));
        await tester.pumpAndSettle();
        await tester.enterText(find.byType(TextField), 'Discard this draft');
        await tester.tap(find.text('Cancel'));
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
        expect(api.decision, isNull);

        await tester.tap(find.text(action));
        await tester.pumpAndSettle();
        expect(find.text('Discard this draft'), findsNothing);
        await tester.enterText(find.byType(TextField), '  Please follow up.  ');
        await tester.tap(find.text('Confirm'));
        await tester.pumpAndSettle();
        expect(tester.takeException(), isNull);
        expect(api.decision, (
          attendance ? 101 : 202,
          attendance ? 'approved' : 'rejected',
          'Please follow up.',
        ));
        expect(find.text('Supervisor remarks'), findsOneWidget);
        expect(find.text('Please follow up.'), findsOneWidget);
      },
    );
  }

  testWidgets('shows sign-in when saved secure storage is unavailable', (
    tester,
  ) async {
    SharedPreferences.setMockInitialValues({
      'ojt_base_url': 'http://192.0.2.1:8000',
    });
    await tester.runAsync(SharedPreferences.getInstance);
    const channel = MethodChannel(
      'plugins.it_nomads.com/flutter_secure_storage',
    );
    final messenger = tester.binding.defaultBinaryMessenger;
    messenger.setMockMethodCallHandler(channel, (_) async {
      throw PlatformException(code: 'unavailable');
    });
    addTearDown(() => messenger.setMockMethodCallHandler(channel, null));
    await tester.pumpWidget(const OjtApp());
    await tester.pumpAndSettle();
    expect(find.text('Sign in'), findsOneWidget);
    expect(
      find.textContaining('Could not restore your session'),
      findsOneWidget,
    );
  });

  test('API field errors stay readable', () {
    expect(
      describeApiError({
        'time_out': ['Time out must be later than time in on the same day.'],
      }),
      contains('later than time in'),
    );
  });

  test('dates and times use the API format', () {
    expect(formatDate(DateTime(2026, 11, 19)), '2026-11-19');
    expect(formatTime(const TimeOfDay(hour: 8, minute: 5)), '08:05:00');
  });

  testWidgets('student opens pending records and account settings at 320px', (
    tester,
  ) async {
    await tester.binding.setSurfaceSize(const Size(320, 640));
    addTearDown(() => tester.binding.setSurfaceSize(null));
    var loggedOut = false;
    await tester.pumpWidget(
      MaterialApp(
        theme: buildOjtTheme(),
        home: InternShell(
          api: _StudentOverviewApi(),
          account: const UserAccount(
            fullName: 'Ana Reyes',
            username: 'intern.ana',
            role: 'intern',
          ),
          onLogout: () async => loggedOut = true,
        ),
      ),
    );
    await tester.pumpAndSettle();
    expect(find.text('55% complete'), findsOneWidget);
    final pending = find.text('Reports waiting');
    await tester.scrollUntilVisible(pending.hitTestable(), 100);
    await tester.tap(pending);
    await tester.pumpAndSettle();
    expect(find.text('Pending report'), findsOneWidget);
    expect(find.text('Approved report'), findsNothing);
    expect(find.text('Write daily report'), findsOneWidget);
    await tester.tap(find.byTooltip('Account settings'));
    await tester.pumpAndSettle();
    expect(find.text('Student intern · intern.ana'), findsOneWidget);
    await tester.tap(find.text('Log out'));
    await tester.pumpAndSettle();
    expect(loggedOut, isTrue);
    expect(tester.takeException(), isNull);
  });

  testWidgets('login screen shows the modern brand treatment', (tester) async {
    await tester.pumpWidget(
      MaterialApp(
        theme: buildOjtTheme(),
        home: LoginScreen(
          initialBaseUrl: 'http://127.0.0.1:8000',
          onSubmit: (baseUrl, username, password) async {
            return UserAccount(
              fullName: 'Ana Reyes',
              username: username,
              role: 'intern',
            );
          },
        ),
      ),
    );
    expect(find.textContaining('OJT Monitor'), findsWidgets);
    expect(find.text('Sign in'), findsOneWidget);
  });

  for (final size in [const Size(320, 568), const Size(412, 915)]) {
    testWidgets('sign-in validates empty credentials at ${size.width}px', (
      tester,
    ) async {
      await tester.binding.setSurfaceSize(size);
      addTearDown(() => tester.binding.setSurfaceSize(null));
      await tester.pumpWidget(
        MaterialApp(
          home: LoginScreen(
            initialBaseUrl: 'http://10.0.2.2:8000',
            onSubmit: (_, _, _) async => throw StateError('Unexpected sign-in'),
          ),
        ),
      );
      final next = find.text('Sign in');
      await tester.scrollUntilVisible(next.hitTestable(), 100);
      await tester.tap(next);
      await tester.pumpAndSettle();
      final submit = find.widgetWithText(FilledButton, 'Continue');
      await tester.scrollUntilVisible(
        submit.hitTestable(),
        100,
        scrollable: find.byType(Scrollable).first,
      );
      await tester.tap(submit);
      await tester.pumpAndSettle();
      expect(find.text('Enter your username and password.'), findsOneWidget);
      expect(tester.takeException(), isNull);
    });
  }
}

class _ReviewApi extends Api {
  _ReviewApi() : super(Session());

  (int, String, String)? decision;

  Map<String, dynamic> _record(int id) => {
    'id': id,
    'date': '2026-11-27',
    'status': decision?.$1 == id ? decision?.$2 : 'pending',
    'supervisor_remarks': decision?.$1 == id ? decision?.$3 : '',
  };

  @override
  Future<List<Map<String, dynamic>>> attendance({
    required int placementId,
  }) async => [
    _record(101)
      ..addAll({'time_in': '08:00', 'time_out': '17:00', 'hours': '9.00'}),
  ];

  @override
  Future<List<Map<String, dynamic>>> accomplishments({
    required int placementId,
  }) async => [
    _record(202)..addAll({
      'activities': 'Documentation',
      'narrative': 'Updated the handbook.',
    }),
  ];

  @override
  Future<void> validateAttendance(int id, String status, String remarks) async {
    decision = (id, status, remarks);
  }

  @override
  Future<void> validateAccomplishment(
    int id,
    String status,
    String remarks,
  ) async {
    decision = (id, status, remarks);
  }
}

class _StudentOverviewApi extends Api {
  _StudentOverviewApi() : super(Session());

  @override
  Future<List<PlacementSummary>> placements() async => [
    PlacementSummary.fromJson({
      'id': 1,
      'organization_name': 'Northwind Studio',
      'supervisor_name': 'Maria Santos',
      'status': 'active',
      'validated_hours': '55.00',
      'required_hours': '100.00',
      'remaining_hours': '45.00',
      'completion_percentage': 55,
      'pending_accomplishment_count': 1,
    }),
  ];

  @override
  Future<List<Map<String, dynamic>>> accomplishments({
    required int placementId,
  }) async => [
    {'date': '2026-11-24', 'activities': 'Pending report', 'status': 'pending'},
    {
      'date': '2026-11-25',
      'activities': 'Approved report',
      'status': 'approved',
    },
  ];
}
