import { useEffect, useState } from "react";
import { Outlet, useLocation, useNavigate, useNavigation } from "react-router-dom";
import DarkModeIcon from "@mui/icons-material/DarkModeOutlined";
import LightModeIcon from "@mui/icons-material/LightModeOutlined";
import LogoutIcon from "@mui/icons-material/Logout";
import MenuIcon from "@mui/icons-material/Menu";
import Box from "@mui/material/Box";
import Drawer from "@mui/material/Drawer";
import IconButton from "@mui/material/IconButton";
import LinearProgress from "@mui/material/LinearProgress";
import Link from "@mui/material/Link";
import { useTheme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import useMediaQuery from "@mui/material/useMediaQuery";
import OfflineStatusIndicator from "./components/OfflineStatusIndicator";
import Toasts from "./components/Toasts";
import UpdateAvailableChip from "./components/UpdateAvailableChip";
import WhatsNew from "./components/WhatsNew";
import { useLogout } from "./hooks/useAuth";
import GlobalSearch from "./navigation/GlobalSearch";
import Sidebar, { HEADER_HEIGHT, SIDEBAR_WIDTH } from "./navigation/Sidebar";
import { useColorMode } from "./theme/ColorModeProvider";
import { useTranslation } from "react-i18next";

// The app shell: a permanent sidebar on desktop (a drawer behind the menu button on
// phones and small tablets) and one slim header with the global search.
const AppShell = () => {
  const { t } = useTranslation();
  const { mode, toggleColorMode } = useColorMode();
  const theme = useTheme();
  const isDesktop = useMediaQuery(theme.breakpoints.up("md"));
  const [drawerOpen, setDrawerOpen] = useState(false);
  const { pathname } = useLocation();
  const navigate = useNavigate();
  // "loading" while a page opened for the first time fetches its code (see router.tsx).
  const navigation = useNavigation();
  const logoutMutation = useLogout();

  // A new page starts at the top, and a drawer left open on a phone closes.
  useEffect(() => {
    setDrawerOpen(false);
  }, [pathname]);

  const handleLogout = () => {
    // Clearing tokens/cache alone doesn't move the user off the current (now-stale)
    // protected page — ProtectedLayout only re-checks auth on navigation, and nothing
    // here triggers one without this explicit redirect.
    logoutMutation.mutate(undefined, { onSuccess: () => navigate("/login", { replace: true }) });
  };

  const themeLabel = mode === "dark" ? t("appShell.lightMode") : t("appShell.darkMode");

  return (
    <Box sx={{ display: "flex", minHeight: "100vh" }}>
      {navigation.state === "loading" ? (
        <LinearProgress
          aria-label={t("common.loading")}
          sx={{ position: "fixed", top: 0, left: 0, right: 0, height: 3, zIndex: "tooltip" }}
        />
      ) : null}
      <Link
        href="#main-content"
        sx={{
          position: "absolute",
          left: -9999,
          top: "auto",
          "&:focus": {
            position: "fixed",
            left: 8,
            top: 8,
            zIndex: (t) => t.zIndex.tooltip,
            p: 1.5,
            bgcolor: "background.paper",
            borderRadius: 1,
          },
        }}
      >
        {t("appShell.skipToMainContent")}
      </Link>

      {isDesktop ? (
        <Box
          component="aside"
          sx={{
            width: SIDEBAR_WIDTH,
            flexShrink: 0,
            position: "sticky",
            top: 0,
            height: "100vh",
            borderRight: 1,
            borderColor: "divider",
          }}
        >
          <Sidebar />
        </Box>
      ) : (
        <Drawer
          open={drawerOpen}
          onClose={() => setDrawerOpen(false)}
          PaperProps={{
            sx: { width: SIDEBAR_WIDTH + 24, border: 0, borderRight: 1, borderColor: "divider" },
          }}
        >
          <Sidebar onNavigate={() => setDrawerOpen(false)} />
        </Drawer>
      )}

      <Box sx={{ flexGrow: 1, minWidth: 0, display: "flex", flexDirection: "column" }}>
        <Box
          component="header"
          sx={{
            position: "sticky",
            top: 0,
            zIndex: (t) => t.zIndex.appBar,
            height: HEADER_HEIGHT,
            flexShrink: 0,
            display: "flex",
            alignItems: "center",
            gap: 1,
            px: { xs: 1, sm: 2 },
            bgcolor: "dct.shell",
            borderBottom: 1,
            borderColor: "divider",
          }}
        >
          {isDesktop ? null : (
            <IconButton
              onClick={() => setDrawerOpen(true)}
              aria-label={t("appShell.openMenu")}
              title={t("appShell.openMenu")}
            >
              <MenuIcon />
            </IconButton>
          )}
          <Box sx={{ flexGrow: 1, minWidth: 0, display: "flex" }}>
            <GlobalSearch />
          </Box>
          <OfflineStatusIndicator />
          <UpdateAvailableChip />
          <Tooltip title={themeLabel}>
            <IconButton onClick={toggleColorMode} aria-label={themeLabel}>
              {mode === "dark" ? <LightModeIcon /> : <DarkModeIcon />}
            </IconButton>
          </Tooltip>
          <Tooltip title={t("common.logOut")}>
            <IconButton onClick={handleLogout} aria-label={t("common.logOut")}>
              <LogoutIcon />
            </IconButton>
          </Tooltip>
        </Box>

        <Box component="main" id="main-content" sx={{ flexGrow: 1, minWidth: 0 }}>
          <Outlet />
        </Box>
      </Box>

      <Toasts />
      <WhatsNew />
    </Box>
  );
};

export default AppShell;
