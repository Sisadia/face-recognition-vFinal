-- phpMyAdmin SQL Dump
-- version 5.1.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1:3306
-- Generation Time: Mar 14, 2022 at 05:33 PM
-- Server version: 8.0.27
-- PHP Version: 7.4.26

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `fra_db`
--

-- --------------------------------------------------------

--
-- Table structure for table `attendancetable`
--

DROP TABLE IF EXISTS `attendancetable`;
CREATE TABLE IF NOT EXISTS `attendancetable` (
  `attendance_id` int NOT NULL AUTO_INCREMENT,
  `time` datetime NOT NULL,
  `student_id` bigint NOT NULL,
  PRIMARY KEY (`attendance_id`)
) ENGINE=InnoDB AUTO_INCREMENT=4 DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

--
-- Dumping data for table `attendancetable`
--

INSERT INTO `attendancetable` (`attendance_id`, `time`, `student_id`) VALUES
(2, '2022-02-08 07:12:57', 48),
(3, '2022-02-08 18:40:29', 47);

-- --------------------------------------------------------

--
-- Table structure for table `auth_group`
--

DROP TABLE IF EXISTS `auth_group`;
CREATE TABLE IF NOT EXISTS `auth_group` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(150) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1;

-- --------------------------------------------------------

--
-- Table structure for table `auth_group_permissions`
--

DROP TABLE IF EXISTS `auth_group_permissions`;
CREATE TABLE IF NOT EXISTS `auth_group_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `group_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_group_permissions_group_id_permission_id_0cd325b0_uniq` (`group_id`,`permission_id`),
  KEY `auth_group_permissio_permission_id_84c5c92e_fk_auth_perm` (`permission_id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1;

-- --------------------------------------------------------

--
-- Table structure for table `auth_permission`
--

DROP TABLE IF EXISTS `auth_permission`;
CREATE TABLE IF NOT EXISTS `auth_permission` (
  `id` int NOT NULL AUTO_INCREMENT,
  `name` varchar(255) NOT NULL,
  `content_type_id` int NOT NULL,
  `codename` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_permission_content_type_id_codename_01ab375a_uniq` (`content_type_id`,`codename`)
) ENGINE=InnoDB AUTO_INCREMENT=77 DEFAULT CHARSET=latin1;

--
-- Dumping data for table `auth_permission`
--

INSERT INTO `auth_permission` (`id`, `name`, `content_type_id`, `codename`) VALUES
(1, 'Can add extended user', 1, 'add_extendeduser'),
(2, 'Can change extended user', 1, 'change_extendeduser'),
(3, 'Can delete extended user', 1, 'delete_extendeduser'),
(4, 'Can view extended user', 1, 'view_extendeduser'),
(5, 'Can add course_m', 2, 'add_course_m'),
(6, 'Can change course_m', 2, 'change_course_m'),
(7, 'Can delete course_m', 2, 'delete_course_m'),
(8, 'Can view course_m', 2, 'view_course_m'),
(9, 'Can add semester_m', 3, 'add_semester_m'),
(10, 'Can change semester_m', 3, 'change_semester_m'),
(11, 'Can delete semester_m', 3, 'delete_semester_m'),
(12, 'Can view semester_m', 3, 'view_semester_m'),
(13, 'Can add division_m', 4, 'add_division_m'),
(14, 'Can change division_m', 4, 'change_division_m'),
(15, 'Can delete division_m', 4, 'delete_division_m'),
(16, 'Can view division_m', 4, 'view_division_m'),
(17, 'Can add batch_m', 5, 'add_batch_m'),
(18, 'Can change batch_m', 5, 'change_batch_m'),
(19, 'Can delete batch_m', 5, 'delete_batch_m'),
(20, 'Can view batch_m', 5, 'view_batch_m'),
(21, 'Can add subject_m', 6, 'add_subject_m'),
(22, 'Can change subject_m', 6, 'change_subject_m'),
(23, 'Can delete subject_m', 6, 'delete_subject_m'),
(24, 'Can view subject_m', 6, 'view_subject_m'),
(25, 'Can add faculty_m', 7, 'add_faculty_m'),
(26, 'Can change faculty_m', 7, 'change_faculty_m'),
(27, 'Can delete faculty_m', 7, 'delete_faculty_m'),
(28, 'Can view faculty_m', 7, 'view_faculty_m'),
(29, 'Can add exam_m', 8, 'add_exam_m'),
(30, 'Can change exam_m', 8, 'change_exam_m'),
(31, 'Can delete exam_m', 8, 'delete_exam_m'),
(32, 'Can view exam_m', 8, 'view_exam_m'),
(33, 'Can add result_m', 9, 'add_result_m'),
(34, 'Can change result_m', 9, 'change_result_m'),
(35, 'Can delete result_m', 9, 'delete_result_m'),
(36, 'Can view result_m', 9, 'view_result_m'),
(37, 'Can add log entry', 10, 'add_logentry'),
(38, 'Can change log entry', 10, 'change_logentry'),
(39, 'Can delete log entry', 10, 'delete_logentry'),
(40, 'Can view log entry', 10, 'view_logentry'),
(41, 'Can add permission', 11, 'add_permission'),
(42, 'Can change permission', 11, 'change_permission'),
(43, 'Can delete permission', 11, 'delete_permission'),
(44, 'Can view permission', 11, 'view_permission'),
(45, 'Can add group', 12, 'add_group'),
(46, 'Can change group', 12, 'change_group'),
(47, 'Can delete group', 12, 'delete_group'),
(48, 'Can view group', 12, 'view_group'),
(49, 'Can add user', 13, 'add_user'),
(50, 'Can change user', 13, 'change_user'),
(51, 'Can delete user', 13, 'delete_user'),
(52, 'Can view user', 13, 'view_user'),
(53, 'Can add content type', 14, 'add_contenttype'),
(54, 'Can change content type', 14, 'change_contenttype'),
(55, 'Can delete content type', 14, 'delete_contenttype'),
(56, 'Can view content type', 14, 'view_contenttype'),
(57, 'Can add session', 15, 'add_session'),
(58, 'Can change session', 15, 'change_session'),
(59, 'Can delete session', 15, 'delete_session'),
(60, 'Can view session', 15, 'view_session'),
(61, 'Can add imagefield model', 16, 'add_imagefieldmodel'),
(62, 'Can change imagefield model', 16, 'change_imagefieldmodel'),
(63, 'Can delete imagefield model', 16, 'delete_imagefieldmodel'),
(64, 'Can view imagefield model', 16, 'view_imagefieldmodel'),
(65, 'Can add student', 17, 'add_student'),
(66, 'Can change student', 17, 'change_student'),
(67, 'Can delete student', 17, 'delete_student'),
(68, 'Can view student', 17, 'view_student'),
(69, 'Can add attendance', 18, 'add_attendance'),
(70, 'Can change attendance', 18, 'change_attendance'),
(71, 'Can delete attendance', 18, 'delete_attendance'),
(72, 'Can view attendance', 18, 'view_attendance'),
(73, 'Can add attendance', 19, 'add_attendance'),
(74, 'Can change attendance', 19, 'change_attendance'),
(75, 'Can delete attendance', 19, 'delete_attendance'),
(76, 'Can view attendance', 19, 'view_attendance');

-- --------------------------------------------------------

--
-- Table structure for table `auth_user`
--

DROP TABLE IF EXISTS `auth_user`;
CREATE TABLE IF NOT EXISTS `auth_user` (
  `id` int NOT NULL AUTO_INCREMENT,
  `password` varchar(128) NOT NULL,
  `last_login` datetime(6) DEFAULT NULL,
  `is_superuser` tinyint(1) NOT NULL,
  `username` varchar(150) NOT NULL,
  `first_name` varchar(150) NOT NULL,
  `last_name` varchar(150) NOT NULL,
  `email` varchar(254) NOT NULL,
  `is_staff` tinyint(1) NOT NULL,
  `is_active` tinyint(1) NOT NULL,
  `date_joined` datetime(6) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `username` (`username`)
) ENGINE=InnoDB AUTO_INCREMENT=73 DEFAULT CHARSET=latin1;

--
-- Dumping data for table `auth_user`
--

INSERT INTO `auth_user` (`id`, `password`, `last_login`, `is_superuser`, `username`, `first_name`, `last_name`, `email`, `is_staff`, `is_active`, `date_joined`) VALUES
(1, 'pbkdf2_sha256$320000$dTK2XIWZfK9vTgTLHyXAHM$M4CMR+oVWACpCFnIjEWyNJtk4fXxVdd/qdaKsmaYnA8=', '2022-03-14 17:14:58.050144', 1, 'admin', '', '', 'admin@gmail.com', 1, 1, '2021-07-19 00:38:12.177788'),
(71, '!P66bFPtXmpRzCsdyQcNwoww3JZwwFCSmPjD0GG2L', NULL, 0, 'sadia', '', '', 'shoronsrs@gmail.com', 0, 1, '2022-02-07 09:26:10.088776'),
(72, '!tEQQs1K3b4GVqSpOoEENBIOGcrCuw3Xb00yw29II', NULL, 0, 'biden', '', '', 'biden@biden.com', 0, 1, '2022-02-08 06:56:17.024364');

-- --------------------------------------------------------

--
-- Table structure for table `auth_user_groups`
--

DROP TABLE IF EXISTS `auth_user_groups`;
CREATE TABLE IF NOT EXISTS `auth_user_groups` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `group_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_groups_user_id_group_id_94350c0c_uniq` (`user_id`,`group_id`),
  KEY `auth_user_groups_group_id_97559544_fk_auth_group_id` (`group_id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1;

-- --------------------------------------------------------

--
-- Table structure for table `auth_user_user_permissions`
--

DROP TABLE IF EXISTS `auth_user_user_permissions`;
CREATE TABLE IF NOT EXISTS `auth_user_user_permissions` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `user_id` int NOT NULL,
  `permission_id` int NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `auth_user_user_permissions_user_id_permission_id_14a6b632_uniq` (`user_id`,`permission_id`),
  KEY `auth_user_user_permi_permission_id_1fbb5f2c_fk_auth_perm` (`permission_id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1;

-- --------------------------------------------------------

--
-- Table structure for table `course_m`
--

DROP TABLE IF EXISTS `course_m`;
CREATE TABLE IF NOT EXISTS `course_m` (
  `course_id` int NOT NULL AUTO_INCREMENT,
  `course_name` varchar(30) DEFAULT NULL,
  `course_code` varchar(10) DEFAULT NULL,
  `semester_name` varchar(10) DEFAULT NULL,
  PRIMARY KEY (`course_id`),
  UNIQUE KEY `course_name` (`course_name`),
  UNIQUE KEY `course_code` (`course_code`)
) ENGINE=InnoDB AUTO_INCREMENT=24 DEFAULT CHARSET=latin1;

--
-- Dumping data for table `course_m`
--

INSERT INTO `course_m` (`course_id`, `course_name`, `course_code`, `semester_name`) VALUES
(19, 'MCA', NULL, NULL),
(20, 'Linear Algebra', 'ALG123', 'Spring2022'),
(21, 'Data Structure', NULL, NULL),
(22, 'Algorithm', NULL, NULL),
(23, 'Introduction to Computer', NULL, NULL);

-- --------------------------------------------------------

--
-- Table structure for table `django_admin_log`
--

DROP TABLE IF EXISTS `django_admin_log`;
CREATE TABLE IF NOT EXISTS `django_admin_log` (
  `id` int NOT NULL AUTO_INCREMENT,
  `action_time` datetime(6) NOT NULL,
  `object_id` longtext,
  `object_repr` varchar(200) NOT NULL,
  `action_flag` smallint UNSIGNED NOT NULL,
  `change_message` longtext NOT NULL,
  `content_type_id` int DEFAULT NULL,
  `user_id` int NOT NULL,
  PRIMARY KEY (`id`),
  KEY `django_admin_log_content_type_id_c4bce8eb_fk_django_co` (`content_type_id`),
  KEY `django_admin_log_user_id_c564eba6_fk_auth_user_id` (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1;

-- --------------------------------------------------------

--
-- Table structure for table `django_content_type`
--

DROP TABLE IF EXISTS `django_content_type`;
CREATE TABLE IF NOT EXISTS `django_content_type` (
  `id` int NOT NULL AUTO_INCREMENT,
  `app_label` varchar(100) NOT NULL,
  `model` varchar(100) NOT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `django_content_type_app_label_model_76bd3d3b_uniq` (`app_label`,`model`)
) ENGINE=InnoDB AUTO_INCREMENT=20 DEFAULT CHARSET=latin1;

--
-- Dumping data for table `django_content_type`
--

INSERT INTO `django_content_type` (`id`, `app_label`, `model`) VALUES
(19, 'Accounts', 'attendance'),
(1, 'Accounts', 'extendeduser'),
(10, 'admin', 'logentry'),
(12, 'auth', 'group'),
(11, 'auth', 'permission'),
(13, 'auth', 'user'),
(5, 'Batch', 'batch_m'),
(14, 'contenttypes', 'contenttype'),
(2, 'Course', 'course_m'),
(4, 'Division', 'division_m'),
(8, 'Exam', 'exam_m'),
(7, 'Faculty_Subject', 'faculty_m'),
(18, 'Home', 'attendance'),
(17, 'Home', 'student'),
(9, 'Result', 'result_m'),
(3, 'Semester', 'semester_m'),
(15, 'sessions', 'session'),
(16, 'Student', 'imagefieldmodel'),
(6, 'Subject', 'subject_m');

-- --------------------------------------------------------

--
-- Table structure for table `django_migrations`
--

DROP TABLE IF EXISTS `django_migrations`;
CREATE TABLE IF NOT EXISTS `django_migrations` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `app` varchar(255) NOT NULL,
  `name` varchar(255) NOT NULL,
  `applied` datetime(6) NOT NULL,
  PRIMARY KEY (`id`)
) ENGINE=InnoDB AUTO_INCREMENT=57 DEFAULT CHARSET=latin1;

--
-- Dumping data for table `django_migrations`
--

INSERT INTO `django_migrations` (`id`, `app`, `name`, `applied`) VALUES
(1, 'contenttypes', '0001_initial', '2021-07-19 00:29:39.741030'),
(2, 'auth', '0001_initial', '2021-07-19 00:29:48.076781'),
(3, 'admin', '0001_initial', '2021-07-19 00:29:50.344455'),
(4, 'admin', '0002_logentry_remove_auto_add', '2021-07-19 00:29:50.402545'),
(5, 'admin', '0003_logentry_add_action_flag_choices', '2021-07-19 00:29:50.590563'),
(6, 'contenttypes', '0002_remove_content_type_name', '2021-07-19 00:29:52.380668'),
(7, 'auth', '0002_alter_permission_name_max_length', '2021-07-19 00:29:54.124076'),
(8, 'auth', '0003_alter_user_email_max_length', '2021-07-19 00:29:57.227458'),
(9, 'auth', '0004_alter_user_username_opts', '2021-07-19 00:29:57.333277'),
(10, 'auth', '0005_alter_user_last_login_null', '2021-07-19 00:29:58.093166'),
(11, 'auth', '0006_require_contenttypes_0002', '2021-07-19 00:29:58.153087'),
(12, 'auth', '0007_alter_validators_add_error_messages', '2021-07-19 00:29:58.230705'),
(13, 'auth', '0008_alter_user_username_max_length', '2021-07-19 00:30:00.356248'),
(14, 'auth', '0009_alter_user_last_name_max_length', '2021-07-19 00:30:01.404096'),
(15, 'auth', '0010_alter_group_name_max_length', '2021-07-19 00:30:02.315729'),
(16, 'auth', '0011_update_proxy_permissions', '2021-07-19 00:30:02.413494'),
(17, 'auth', '0012_alter_user_first_name_max_length', '2021-07-19 00:30:03.527487'),
(18, 'sessions', '0001_initial', '2021-07-19 00:30:04.050088'),
(19, 'Accounts', '0001_initial', '2021-07-19 00:30:52.964104'),
(20, 'Course', '0001_initial', '2021-07-19 00:31:36.849775'),
(21, 'Semester', '0001_initial', '2021-07-19 00:31:50.467402'),
(22, 'Batch', '0001_initial', '2021-07-19 00:32:04.319016'),
(23, 'Division', '0001_initial', '2021-07-19 00:32:16.986143'),
(24, 'Subject', '0001_initial', '2021-07-19 00:33:01.042976'),
(25, 'Faculty_Subject', '0001_initial', '2021-07-19 00:33:26.848071'),
(26, 'Exam', '0001_initial', '2021-07-19 00:33:51.115670'),
(27, 'Result', '0001_initial', '2021-07-19 00:34:07.644479'),
(28, 'Faculty_Subject', '0002_alter_faculty_m_table', '2021-07-19 00:36:43.123535'),
(29, 'Accounts', '0002_rename_subject_name_extendeduser_elective_subject', '2021-07-19 01:22:54.774820'),
(30, 'Accounts', '0003_auto_20210720_0138', '2021-07-19 20:08:34.280827'),
(31, 'Accounts', '0004_alter_extendeduser_enrollment_number', '2021-07-19 20:44:33.382058'),
(32, 'Result', '0002_alter_result_m_enrollment_number', '2021-07-19 20:59:14.739781'),
(33, 'Semester', '0002_alter_semester_m_semester_name', '2021-07-20 18:15:30.851862'),
(34, 'Division', '0002_alter_division_m_division_name', '2021-07-20 20:09:08.494986'),
(35, 'Subject', '0002_subject_m_subject_code', '2021-07-20 20:45:04.468390'),
(36, 'Subject', '0003_alter_subject_m_subject_type', '2021-07-20 20:48:48.265880'),
(37, 'Course', '0002_alter_course_m_director_id', '2021-07-23 09:04:00.035403'),
(38, 'Course', '0003_auto_20220128_2336', '2022-01-28 17:37:15.880028'),
(39, 'Course', '0004_auto_20220129_0129', '2022-01-28 19:30:48.771614'),
(40, 'Student', '0001_initial', '2022-01-31 16:44:21.410008'),
(41, 'Accounts', '0005_extendeduser_image', '2022-01-31 17:02:38.907670'),
(42, 'Accounts', '0006_alter_extendeduser_image', '2022-01-31 17:11:50.554636'),
(43, 'Accounts', '0007_alter_extendeduser_image', '2022-02-01 14:41:30.639727'),
(44, 'Home', '0001_initial', '2022-02-01 18:32:27.305872'),
(45, 'Home', '0002_auto_20220131_2244', '2022-02-01 18:32:28.244250'),
(46, 'Home', '0003_rename_student_id_attendance_student', '2022-02-01 18:32:28.658662'),
(47, 'Accounts', '0008_auto_20220202_1213', '2022-02-02 06:13:23.507611'),
(48, 'Accounts', '0009_extendeduser_user_role', '2022-02-02 06:40:28.611324'),
(49, 'Accounts', '0005_extendeduser_image_extendeduser_student_id', '2022-02-02 08:00:58.196924'),
(50, 'Accounts', '0010_auto_20220202_2246', '2022-02-02 16:46:56.398120'),
(51, 'Accounts', '0011_alter_extendeduser_image', '2022-02-03 13:59:32.728011'),
(52, 'Accounts', '0012_alter_extendeduser_image', '2022-02-03 14:41:31.619686'),
(53, 'Accounts', '0013_alter_extendeduser_image', '2022-02-05 10:10:02.860675'),
(54, 'Accounts', '0014_attendance_name', '2022-02-07 10:51:41.746667'),
(55, 'Course', '0005_remove_course_m_faculty_id', '2022-02-07 11:35:31.791091'),
(56, 'Accounts', '0014_alter_attendance_table', '2022-02-08 06:53:58.256438');

-- --------------------------------------------------------

--
-- Table structure for table `django_session`
--

DROP TABLE IF EXISTS `django_session`;
CREATE TABLE IF NOT EXISTS `django_session` (
  `session_key` varchar(40) NOT NULL,
  `session_data` longtext NOT NULL,
  `expire_date` datetime(6) NOT NULL,
  PRIMARY KEY (`session_key`),
  KEY `django_session_expire_date_a5c62663` (`expire_date`)
) ENGINE=InnoDB DEFAULT CHARSET=latin1;

--
-- Dumping data for table `django_session`
--

INSERT INTO `django_session` (`session_key`, `session_data`, `expire_date`) VALUES
('3d4y5u86iaxt6eu1nw8qdrmufdbse00i', '.eJxVjMsOwiAQRf-FtSFAeUxduvcbyMxApWogKe3K-O_apAvd3nPOfYmI21ri1vMS5yTOQovT70bIj1x3kO5Yb01yq-syk9wVedAury3l5-Vw_w4K9vKtWVEwThvDHABhHJgykB5wnNho7wYPACaAB04alPV2AkoIyXpQ2jnx_gDNgzb0:1nFEod:Lf9UT-prqaxoVVzt5BY9Rbp3ib1Xvb1VIJaiVqb8O-A', '2022-02-16 12:32:51.716458'),
('4wyaldkt0cxrfpuh5yapqsgkwwbaps6l', '.eJxVjMEOwiAQRP-FsyHQQhc8eu83ENjdStVAUtqT8d9tkx70Npn3Zt4ixG3NYWu8hJnEVWhx-e1SxCeXA9AjlnuVWMu6zEkeijxpk2Mlft1O9-8gx5b3NYMxRmOCwZHp_Z69RWsdcEQiVMyJBujZcqcia7Aandeeu54VmGkSny_cCDfk:1nToHa:IlrOdbsCNN-20zV213CjIYcXxXk54XavQVBztBB8ne4', '2022-03-28 17:14:58.059145'),
('72jagc0k7u0n4jfbtmbffp71fhvy1im6', '.eJxVjMEOwiAQRP-FsyFAYaUevfsNZHcBqRpISnsy_rtt0oMeZ96beYuA61LC2tMcpiguwojTb0fIz1R3EB9Y701yq8s8kdwVedAuby2m1_Vw_w4K9rKtUevEQDgiG2O9jQDOsht5cNpAJlR-iI637IHYKTgPWZnsAcgoz1l8vuESN58:1m5IIG:zK8qzTi9a13Lga-VNTQeUeU_pYeRSOBc9qKXRqCLZ9c', '2021-08-02 01:42:04.557894'),
('krobvh2hm5lsqi8gndbmuxfr82cih9re', '.eJxVjMEOwiAQRP-FsyFAYaUevfsNZHcBqRpISnsy_rtt0oMeZ96beYuA61LC2tMcpiguwojTb0fIz1R3EB9Y701yq8s8kdwVedAuby2m1_Vw_w4K9rKtUevEQDgiG2O9jQDOsht5cNpAJlR-iI637IHYKTgPWZnsAcgoz1l8vuESN58:1m5UVF:2d6bar9HqtK5NhnAjynnItzQ5NT3uT_b_pDJ2Yf370k', '2021-08-02 14:44:17.737815'),
('ooxfz0zt8mgh3gogqgngu9ky7pxnkziw', '.eJxVjDsOwyAQBe9CHSEwLIaU6X0GtMsnOIlAMnYV5e6xJRdJ-2bmvZnHbS1-62nxc2RXJh27_I6E4ZnqQeID673x0Oq6zMQPhZ-086nF9Lqd7t9BwV722lCALGQQlLVyDiCNNlMWqJw0BiIKDUSgklVZx4SDMWHUaOOuD6iQfb4UDjhn:1m5zGI:YBDMnukJB5L849H1Wg0iXD1Iil0-BZ7f59xXB7VKFKo', '2021-08-03 23:34:54.213757'),
('opr7g7j8vuhfdz1emqxmz4c6irk01iql', '.eJxVjMEOwiAQRP-FsyHQQhc8eu83ENjdStVAUtqT8d9tkx70Npn3Zt4ixG3NYWu8hJnEVWhx-e1SxCeXA9AjlnuVWMu6zEkeijxpk2Mlft1O9-8gx5b3NYMxRmOCwZHp_Z69RWsdcEQiVMyJBujZcqcia7Aandeeu54VmGkSny_cCDfk:1nHlVI:TvALQbh_2hTxo2aXWP8xGWonYYE48ZU6yL8TLzZ9PxQ', '2022-02-23 11:51:20.417896'),
('smybrdby6m91fk0x4yb2jvi2x3ipllqj', '.eJxVjMEOwiAQRP-FsyHQQhc8eu83ENjdStVAUtqT8d9tkx70Npn3Zt4ixG3NYWu8hJnEVWhx-e1SxCeXA9AjlnuVWMu6zEkeijxpk2Mlft1O9-8gx5b3NYMxRmOCwZHp_Z69RWsdcEQiVMyJBujZcqcia7Aandeeu54VmGkSny_cCDfk:1nGmKJ:6stybZZ3mPY5h1ONkMFnIHjywjZI6_daIu2g0Q0dBqs', '2022-02-20 18:31:55.192607'),
('w38my999zf8tfatkevvwnxsu6z00n1f6', '.eJxVjMEOwiAQRP-FsyFAYaUevfsNZHcBqRpISnsy_rtt0oMeZ96beYuA61LC2tMcpiguwojTb0fIz1R3EB9Y701yq8s8kdwVedAuby2m1_Vw_w4K9rKtUevEQDgiG2O9jQDOsht5cNpAJlR-iI637IHYKTgPWZnsAcgoz1l8vuESN58:1m5txk:wDjmcp9XsfgmVsbuQ0JIXBYlwg1bTCq0rGcJ9Tj5AVE', '2021-08-03 17:55:24.533640');

-- --------------------------------------------------------

--
-- Table structure for table `extendeduser`
--

DROP TABLE IF EXISTS `extendeduser`;
CREATE TABLE IF NOT EXISTS `extendeduser` (
  `id` bigint NOT NULL AUTO_INCREMENT,
  `name` varchar(30) NOT NULL,
  `email` varchar(50) NOT NULL,
  `course_name` varchar(30) DEFAULT NULL,
  `semester_name` varchar(30) DEFAULT NULL,
  `user_id` int NOT NULL,
  `user_role` varchar(20) DEFAULT NULL,
  `image` varchar(100) DEFAULT NULL,
  `student_id` varchar(30) DEFAULT NULL,
  PRIMARY KEY (`id`),
  UNIQUE KEY `email` (`email`),
  UNIQUE KEY `user_id` (`user_id`)
) ENGINE=InnoDB AUTO_INCREMENT=49 DEFAULT CHARSET=latin1;

--
-- Dumping data for table `extendeduser`
--

INSERT INTO `extendeduser` (`id`, `name`, `email`, `course_name`, `semester_name`, `user_id`, `user_role`, `image`, `student_id`) VALUES
(7, 'Admin', 'admin@gmail.com', 'MCA', NULL, 1, 'Admin', NULL, NULL),
(47, 'Sadia Islam', 'shoronsrs@gmail.com', 'Introduction to Computer', 'Spring 2021', 71, NULL, '/media/Sadia.jpg', '12'),
(48, 'Biden', 'biden@biden.com', 'Data Structure', 'Spring 2020', 72, NULL, '/media/biden.jpg', '02');
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
