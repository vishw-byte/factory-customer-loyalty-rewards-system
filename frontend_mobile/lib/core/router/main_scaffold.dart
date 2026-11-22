import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import '../constants/app_colors.dart';

class MainScaffold extends StatelessWidget {
  final StatefulNavigationShell navigationShell;

  const MainScaffold({super.key, required this.navigationShell});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: navigationShell,
      bottomNavigationBar: Container(
        decoration: const BoxDecoration(
          border: Border(top: BorderSide(color: AppColors.border, width: 1)),
        ),
        child: NavigationBar(
          selectedIndex: navigationShell.currentIndex,
          onDestinationSelected: (index) {
            navigationShell.goBranch(
              index,
              initialLocation: index == navigationShell.currentIndex,
            );
          },
          backgroundColor: AppColors.surface,
          indicatorColor: AppColors.primary.withValues(alpha: 0.2),
          elevation: 0,
          destinations: const [
            NavigationDestination(
              icon: Icon(Icons.home_outlined, color: AppColors.textMuted),
              selectedIcon: Icon(
                Icons.home_rounded,
                color: AppColors.primaryLight,
              ),
              label: 'Home',
            ),
            NavigationDestination(
              icon: Icon(
                Icons.qr_code_scanner_outlined,
                color: AppColors.textMuted,
              ),
              selectedIcon: Icon(
                Icons.qr_code_scanner_rounded,
                color: AppColors.primaryLight,
              ),
              label: 'Scan QR',
            ),
            NavigationDestination(
              icon: Icon(
                Icons.account_balance_wallet_outlined,
                color: AppColors.textMuted,
              ),
              selectedIcon: Icon(
                Icons.account_balance_wallet_rounded,
                color: AppColors.primaryLight,
              ),
              label: 'Wallet',
            ),
            NavigationDestination(
              icon: Icon(
                Icons.card_giftcard_outlined,
                color: AppColors.textMuted,
              ),
              selectedIcon: Icon(
                Icons.card_giftcard_rounded,
                color: AppColors.primaryLight,
              ),
              label: 'Rewards',
            ),
          ],
        ),
      ),
    );
  }
}
