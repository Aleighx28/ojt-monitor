import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

class OjtColors {
  static const primary = Color(0xFF4F46E5);
  static const ink = Color(0xFF111827);
  static const mist = Color(0xFFF8FAFC);
  static const paper = Color(0xFFFFFFFF);
  static const line = Color(0xFFE5E7EB);
  static const controlBorder = Color(0xFF64748B);
  static const muted = Color(0xFF475569);
  static const softGreen = Color(0xFFECFDF5);
  static const softPink = Color(0xFFFEF2F2);
  static const softBlue = Color(0xFFEEF2FF);
  static const softYellow = Color(0xFFFFFBEB);
  static const success = Color(0xFF166534);
  static const warning = Color(0xFF92400E);
  static const danger = Color(0xFF991B1B);
}

ThemeData buildOjtTheme() {
  final base = ThemeData(
    useMaterial3: true,
    brightness: Brightness.light,
    colorScheme: const ColorScheme.light(
      primary: OjtColors.primary,
      onPrimary: Colors.white,
      secondary: OjtColors.ink,
      surface: OjtColors.paper,
      error: OjtColors.danger,
    ),
    scaffoldBackgroundColor: OjtColors.mist,
  );

  final textTheme = GoogleFonts.interTextTheme(
    base.textTheme,
  ).apply(bodyColor: OjtColors.ink, displayColor: OjtColors.ink);

  return base.copyWith(
    textTheme: textTheme,
    appBarTheme: AppBarTheme(
      backgroundColor: OjtColors.mist,
      foregroundColor: OjtColors.ink,
      elevation: 0,
      scrolledUnderElevation: 0,
      centerTitle: false,
      titleTextStyle: GoogleFonts.inter(
        fontSize: 28,
        fontWeight: FontWeight.w700,
        color: OjtColors.ink,
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: OjtColors.paper,
      contentPadding: const EdgeInsets.symmetric(horizontal: 18, vertical: 16),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: OjtColors.controlBorder),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: OjtColors.controlBorder),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: OjtColors.primary, width: 1.4),
      ),
      labelStyle: const TextStyle(color: OjtColors.muted),
      helperStyle: const TextStyle(color: OjtColors.muted, fontSize: 12),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(
        backgroundColor: OjtColors.primary,
        foregroundColor: Colors.white,
        elevation: 0,
        minimumSize: const Size.fromHeight(54),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        textStyle: GoogleFonts.inter(fontWeight: FontWeight.w700, fontSize: 16),
      ),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        foregroundColor: OjtColors.ink,
        minimumSize: const Size.fromHeight(50),
        side: const BorderSide(color: OjtColors.controlBorder),
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        textStyle: GoogleFonts.inter(fontWeight: FontWeight.w600),
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(
        foregroundColor: OjtColors.ink,
        textStyle: GoogleFonts.inter(fontWeight: FontWeight.w600),
      ),
    ),
    snackBarTheme: SnackBarThemeData(
      behavior: SnackBarBehavior.floating,
      backgroundColor: OjtColors.primary,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
    ),
    dividerColor: OjtColors.line,
  );
}

class SoftCard extends StatelessWidget {
  const SoftCard({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(18),
    this.color = OjtColors.paper,
    this.onTap,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final Color color;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final content = Container(
      width: double.infinity,
      padding: padding,
      decoration: BoxDecoration(
        color: color,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(
          color: color == OjtColors.paper
              ? OjtColors.line
              : color.withValues(alpha: 0.0),
        ),
      ),
      child: child,
    );
    if (onTap == null) return content;
    return Material(
      color: Colors.transparent,
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(16),
        child: content,
      ),
    );
  }
}

/// Alias used by older screens.
class SoftSurface extends SoftCard {
  const SoftSurface({
    super.key,
    required super.child,
    super.padding,
    super.color,
  });
}

class SectionLabel extends StatelessWidget {
  const SectionLabel(this.text, {super.key});

  final String text;

  @override
  Widget build(BuildContext context) {
    return Text(
      text,
      style: GoogleFonts.inter(
        fontSize: 13,
        fontWeight: FontWeight.w600,
        color: OjtColors.muted,
      ),
    );
  }
}

class StatusChip extends StatelessWidget {
  const StatusChip({super.key, required this.status});

  final String status;

  @override
  Widget build(BuildContext context) {
    final normalized = status.toLowerCase();
    final Color bg;
    final Color fg;
    switch (normalized) {
      case 'approved':
      case 'active':
      case 'completed':
      case 'final':
        bg = OjtColors.softGreen;
        fg = OjtColors.success;
      case 'rejected':
      case 'withdrawn':
        bg = OjtColors.softPink;
        fg = OjtColors.danger;
      default:
        bg = OjtColors.softYellow;
        fg = OjtColors.warning;
    }
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(999),
      ),
      child: Text(
        status.replaceAll('_', ' '),
        style: GoogleFonts.inter(
          fontSize: 12,
          fontWeight: FontWeight.w700,
          color: fg,
        ),
      ),
    );
  }
}

class EmptyState extends StatelessWidget {
  const EmptyState({
    super.key,
    required this.icon,
    required this.title,
    required this.body,
    this.action,
    this.onPressed,
    this.secondaryAction,
  });

  final IconData icon;
  final String title;
  final String body;
  final String? action;
  final Future<void> Function()? onPressed;
  final Widget? secondaryAction;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: SoftCard(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Container(
                width: 64,
                height: 64,
                decoration: BoxDecoration(
                  color: OjtColors.softGreen,
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Icon(icon, color: OjtColors.ink),
              ),
              const SizedBox(height: 16),
              Text(
                title,
                textAlign: TextAlign.center,
                style: Theme.of(
                  context,
                ).textTheme.titleLarge?.copyWith(fontWeight: FontWeight.w700),
              ),
              const SizedBox(height: 8),
              Text(
                body,
                textAlign: TextAlign.center,
                style: const TextStyle(color: OjtColors.muted, height: 1.45),
              ),
              if (action != null && onPressed != null) ...[
                const SizedBox(height: 18),
                FilledButton(onPressed: onPressed, child: Text(action!)),
              ],
              ?secondaryAction,
            ],
          ),
        ),
      ),
    );
  }
}

class PickerTile extends StatelessWidget {
  const PickerTile({
    super.key,
    required this.icon,
    required this.label,
    required this.value,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final String value;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return SoftCard(
      color: OjtColors.mist,
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      onTap: onTap,
      child: Row(
        children: [
          Container(
            width: 42,
            height: 42,
            decoration: BoxDecoration(
              color: OjtColors.paper,
              borderRadius: BorderRadius.circular(16),
            ),
            child: Icon(icon, size: 20),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  label,
                  style: const TextStyle(
                    color: OjtColors.muted,
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  value,
                  style: const TextStyle(
                    fontWeight: FontWeight.w700,
                    fontSize: 15,
                  ),
                ),
              ],
            ),
          ),
          const Icon(Icons.expand_more_rounded, color: OjtColors.muted),
        ],
      ),
    );
  }
}

const tabularNumbers = <FontFeature>[FontFeature.tabularFigures()];

class AccountButton extends StatelessWidget {
  const AccountButton({
    super.key,
    required this.name,
    required this.username,
    required this.role,
    required this.onLogout,
  });

  final String name;
  final String username;
  final String role;
  final Future<void> Function() onLogout;

  @override
  Widget build(BuildContext context) {
    return IconButton(
      tooltip: 'Account settings',
      onPressed: () => showModalBottomSheet<void>(
        context: context,
        useSafeArea: true,
        showDragHandle: true,
        backgroundColor: OjtColors.paper,
        builder: (sheetContext) => SafeArea(
          top: false,
          child: SingleChildScrollView(
            padding: const EdgeInsets.fromLTRB(24, 0, 24, 24),
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(
                  'Account',
                  style: Theme.of(context).textTheme.headlineSmall,
                ),
                const SizedBox(height: 12),
                Text(name, style: Theme.of(context).textTheme.titleMedium),
                Text(
                  '$role · $username',
                  style: const TextStyle(color: OjtColors.muted),
                ),
                const SizedBox(height: 20),
                OutlinedButton.icon(
                  onPressed: () {
                    Navigator.of(sheetContext).pop();
                    onLogout();
                  },
                  icon: const Icon(Icons.logout_rounded),
                  label: const Text('Log out'),
                ),
              ],
            ),
          ),
        ),
      ),
      icon: CircleAvatar(
        backgroundColor: OjtColors.softBlue,
        foregroundColor: OjtColors.primary,
        child: Text(
          initialsOf(name),
          style: const TextStyle(fontWeight: FontWeight.w700),
        ),
      ),
    );
  }
}

class FilterChipBar extends StatelessWidget {
  const FilterChipBar({
    super.key,
    required this.labels,
    required this.selected,
    required this.onSelected,
  });

  final List<String> labels;
  final int selected;
  final ValueChanged<int> onSelected;

  @override
  Widget build(BuildContext context) {
    return Wrap(
      spacing: 8,
      runSpacing: 4,
      children: [
        for (var i = 0; i < labels.length; i++)
          ChoiceChip(
            label: Text(labels[i]),
            selected: selected == i,
            onSelected: (_) => onSelected(i),
            selectedColor: OjtColors.softBlue,
            backgroundColor: OjtColors.paper,
            checkmarkColor: OjtColors.primary,
            side: BorderSide(
              color: selected == i
                  ? OjtColors.primary
                  : OjtColors.controlBorder,
            ),
            labelStyle: TextStyle(
              color: selected == i ? OjtColors.primary : OjtColors.ink,
              fontWeight: FontWeight.w600,
            ),
          ),
      ],
    );
  }
}

String initialsOf(String name) {
  final parts = name
      .trim()
      .split(RegExp(r'\s+'))
      .where((part) => part.isNotEmpty)
      .toList();
  if (parts.isEmpty) return 'O';
  if (parts.length == 1) return parts.first.substring(0, 1).toUpperCase();
  return (parts.first.substring(0, 1) + parts.last.substring(0, 1))
      .toUpperCase();
}
