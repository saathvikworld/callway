import 'package:flutter/material.dart';

class AppTheme {
  // Obsidian Titanium (Apple-inspired OLED dark palette)
  static const Color deepNavy = Color(0xFF000000);
  static const Color navy = Color(0xFF0A0B0F);
  static const Color cardNavy = Color(0xFF111216);
  static const Color elevatedNavy = Color(0xFF191B22);
  static const Color electricBlue = Color(0xFF2997FF);
  static const Color cyanAccent = Color(0xFF5AC8FA);
  static const Color textWhite = Color(0xFFF5F5F7);
  static const Color textMuted = Color(0xFF86868B);
  static const Color successGreen = Color(0xFF30D158);
  static const Color warningAmber = Color(0xFFFFD60A);
  static const Color dangerRed = Color(0xFFFF453A);

  // Cupertino Frost (Apple-inspired light palette)
  static const Color cupertinoCanvas = Color(0xFFF5F5F7);
  static const Color cupertinoCard = Color(0xFFFFFFFF);
  static const Color cupertinoBlue = Color(0xFF0071E3);
  static const Color cupertinoInk = Color(0xFF1D1D1F);

  static ThemeData darkTheme() {
    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.dark,
      scaffoldBackgroundColor: deepNavy,
      colorScheme: const ColorScheme.dark(
        primary: electricBlue,
        secondary: cyanAccent,
        surface: cardNavy,
        error: dangerRed,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: navy,
        foregroundColor: textWhite,
        elevation: 0,
        centerTitle: false,
      ),
      cardTheme: CardThemeData(
        color: cardNavy,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(22),
          side: BorderSide(color: Colors.white.withOpacity(0.09)),
        ),
      ),
      elevatedButtonTheme: ElevatedButtonThemeData(
        style: ElevatedButton.styleFrom(
          shape: const StadiumBorder(),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 13),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: navy,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: Colors.white.withOpacity(0.1)),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: BorderSide(color: Colors.white.withOpacity(0.1)),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: electricBlue),
        ),
      ),
    );
  }

  static ThemeData lightTheme() {
    return ThemeData(
      useMaterial3: true,
      brightness: Brightness.light,
      scaffoldBackgroundColor: cupertinoCanvas,
      colorScheme: const ColorScheme.light(
        primary: cupertinoBlue,
        secondary: electricBlue,
        surface: cupertinoCard,
        error: dangerRed,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: cupertinoCanvas,
        foregroundColor: cupertinoInk,
        elevation: 0,
      ),
      cardTheme: CardThemeData(
        color: cupertinoCard,
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(22),
          side: BorderSide(color: Colors.black.withOpacity(0.07)),
        ),
      ),
    );
  }
}
